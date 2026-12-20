import {useEffect, useState} from 'react';
import type {FormEvent, ReactNode} from 'react';
import {createRoot} from 'react-dom/client';
import {request, requestWithBytes} from './api.ts';
import {config, parseResult, plot, rows, stations} from './model.ts';
import type {Data, RunResult, Station} from './model.ts';
import './styles.css';

type Pane = 'models' | 'evidence' | 'history';
type PaneState = Record<Pane, {data?: Data[]; error?: string}>;
const errorMessage = (error: unknown) => error instanceof Error ? error.message : 'Unexpected local error.';
const serial = (value: unknown) => JSON.stringify(value, null, 2) ?? 'Not supplied';
const stationName = (id: Station) => stations.find(([value]) => value === id)?.[1] ?? id;
const fmt = (value: number) => new Intl.NumberFormat(undefined, {maximumSignificantDigits:6}).format(value);

function Chart({name, values, baseline}: {name: string; values: number[]; baseline?: number[]}) {
  const lines = plot(baseline ? [values, baseline] : [values]);
  const stats = {start:values[0], end:values.at(-1)!, low:Math.min(...values), high:Math.max(...values)};
  return <figure className="plot">
    <figcaption>{name}</figcaption>
    <svg viewBox="0 0 800 185" role="img" aria-label={name + ' over simulation ticks'}>
      {[16,66,116,166].map(y => <line key={y} x1="24" x2="776" y1={y} y2={y} className="grid-line"/>)}
      {baseline && <polyline points={lines[1]} className="baseline"/>}
      <polyline points={lines[0]} className="result-line"/>
      {values.length === 1 && <circle cx={24} cy={Number(lines[0].split(',')[1])} r={5} className="result-dot"/>}
    </svg>
    <p className="scale">Start {fmt(stats.start)} · End {fmt(stats.end)} · Range {fmt(stats.low)} to {fmt(stats.high)}</p>
  </figure>;
}

function Facts({title, value}: {title: string; value: unknown}) {
  return <details><summary>{title}</summary><pre>{serial(value)}</pre></details>;
}

function Overlay({result, pinned}: {result: RunResult; pinned: RunResult | null}) {
  const comparable = pinned?.station === result.station;
  const shared = comparable ? Object.keys(result.series).filter(name => Object.hasOwn(pinned!.series, name)
    && pinned!.series[name].length === result.series[name].length) : [];
  return <>
    {pinned && <p className="note">{shared.length
      ? 'Dashed line: pinned run. Matching channels and tick counts share an axis.'
      : 'The pinned run is not directly comparable: station, channels or tick counts do not match.'}</p>}
    <div className="plots">{Object.entries(result.series).map(([name, values]) =>
      <Chart key={name} name={name} values={values} baseline={shared.includes(name) ? pinned!.series[name] : undefined}/>)}</div>
    {!Object.keys(result.series).length && <p>No numerical series were reported for this run. See its evidence below.</p>}
    <Facts title="Model measurements and uncertainty, when supplied" value={result.metrics}/>
    {comparable && <Facts title="Pinned run measurements (not a clinical comparison)" value={pinned!.metrics}/>}
  </>;
}

function Metadata({name, state, refresh}: {name: Pane; state: PaneState[Pane]; refresh: () => void}) {
  const labels = {models:'Model registry', evidence:'Evidence and literature registry', history:'Local experiment history'};
  let body: ReactNode;
  if (state.error) body = <p role="alert" className="error">{state.error}</p>;
  else if (!state.data) body = <p>Reading the local {name} endpoint…</p>;
  else if (!state.data.length) body = <p>No entries reported by the local runner.</p>;
  else body = <ol className="entries">{state.data.map((entry, i) => <li key={i}>
    <Facts title={String(entry.title ?? entry.label ?? entry.station ?? entry.id ?? 'Record ' + (i + 1)).slice(0,180)} value={entry}/>
  </li>)}</ol>;
  return <section className="panel meta" aria-label={labels[name]}>
    <div className="split"><h2>{labels[name]}</h2><button type="button" onClick={refresh}>Refresh</button></div>
    {body}
  </section>;
}

function download(result: RunResult, raw: string) {
  const resource = URL.createObjectURL(new Blob([raw], {type:'application/json'}));
  const link = document.createElement('a');
  link.href = resource;
  link.download = 'phivitanova-' + result.station + '-experiment.json';
  link.click();
  setTimeout(() => URL.revokeObjectURL(resource), 1_000);
}

function App() {
  const [station, setStation] = useState<Station>('r01');
  const [seed, setSeed] = useState('0');
  const [steps, setSteps] = useState('64');
  const [scale, setScale] = useState('1');
  const [result, setResult] = useState<RunResult|null>(null);
  const [resultRaw, setResultRaw] = useState('');
  const [pinned, setPinned] = useState<RunResult|null>(null);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState('');
  const [panes, setPanes] = useState<PaneState>({models:{}, evidence:{}, history:{}});

  async function load(name: Pane) {
    setPanes(old => ({...old, [name]:{}}));
    try {
      const path = {models:'/api/models', evidence:'/api/evidence', history:'/api/history'} as const;
      const data = rows(await request(path[name]), name);
      setPanes(old => ({...old, [name]:{data}}));
    } catch (issue) {
      setPanes(old => ({...old, [name]:{error:errorMessage(issue)}}));
    }
  }

  useEffect(() => {
    void load('models'); void load('history'); void load('evidence');
  }, []);

  async function run(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending) return;
    setError('');
    try {
      const inputs = config(station, seed, steps, scale);
      setPending(true);
      const wire = await requestWithBytes('/api/run', 'POST', inputs);
      const received = parseResult(wire.payload, station);
      setResultRaw(wire.raw);
      setResult(received);
      void load('history');
    } catch (problem) {
      setError(errorMessage(problem));
    } finally {
      setPending(false);
    }
  }

  return <>
    <a className="skip" href="#lab">Skip to simulation</a>
    <header className="top">
      <p className="eyebrow">PHI369 LABS · LOCAL RESEARCH ONLY</p>
      <h1>ΦVitaNova</h1>
      <p className="subtitle">Living Research Observatory</p>
      <p className="intro">Run abstract models, inspect uncertainty, and preserve reproducible research receipts. All inputs are synthetic and dimensionless. No patient data, diagnosis, treatment or device control.</p>
    </header>
    <div className="layout">
      <nav aria-label="Research stations" className="panel stations">
        <h2>Nine stations</h2>
        {stations.map(([id,label],index) => <button key={id} type="button" aria-current={id === station ? 'true' : undefined}
          className={id === station ? 'active' : ''} disabled={pending}
          onClick={() => {setStation(id);setError('');}}>
          <span>Φ{String(index+1).padStart(2,'0')}</span>{label}
        </button>)}
      </nav>
      <main id="lab">
        <section className="panel run-panel" aria-labelledby="lab-title">
          <p className="eyebrow">SYNTHETIC RESEARCH FIXTURE</p>
          <h2 id="lab-title">{stationName(station)}</h2>
          <form onSubmit={run}>
            <div className="controls">
              <label>Seed<input type="text" inputMode="numeric" value={seed} disabled={pending} onChange={e => setSeed(e.target.value)} /></label>
              <label>Steps<input type="text" inputMode="numeric" value={steps} disabled={pending} onChange={e => setSteps(e.target.value)} /></label>
              <label>Dimensionless scale<input type="text" inputMode="decimal" value={scale} disabled={pending} onChange={e => setScale(e.target.value)} /></label>
            </div>
            <p className="note">Seed 0–4294967295 · 8–256 ticks · 0.25–2 scale</p>
            <button className="primary" type="submit" disabled={pending}>{pending ? 'Running…' : 'Run local experiment'}</button>
          </form>
          <p role="status">{result && !pending ? 'Last completed experiment: ' + stationName(result.station) : ''}</p>
          {error && <p role="alert" className="error">{error} {result && 'The last completed result is unchanged.'}</p>}
        </section>
        {result && <section className="panel" aria-label="Last completed experiment">
          <div className="split"><h2>Last run: {stationName(result.station)}</h2><span className="badge">{result.classification}</span></div>
          <div className="actions">
            <button type="button" onClick={() => download(result, resultRaw)}>Export run JSON</button>
            <button type="button" onClick={() => setPinned(result)}>Pin as comparison baseline</button>
            {pinned && <button type="button" onClick={() => setPinned(null)}>Clear baseline</button>}
          </div>
          <p className="note">Model outputs are not measurements of any actual person or biological system.</p>
          <Overlay result={result} pinned={pinned}/>
          <Facts title="Model limitations" value={result.limitations}/>
          <Facts title="Guardian admission evidence" value={result.guardian}/>
          <Facts title="Reproduction receipt" value={result.receipt}/>
        </section>}
        <div className="meta-grid">
          {(['models','evidence','history'] as const).map(name => <Metadata key={name} name={name} state={panes[name]} refresh={() => void load(name)}/>)}
        </div>
      </main>
    </div>
    <footer>Simulation is not clinical evidence. Scientific evidence does not grant authority.</footer>
  </>;
}

createRoot(document.getElementById('root')!).render(<App/>);
