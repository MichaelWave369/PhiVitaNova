import {test} from 'node:test';
import assert from 'node:assert/strict';
import {config, parseResult, plot, rows, stations} from '../src/model.ts';

test('nine distinct stations and exact inclusive config boundaries', () => {
  assert.equal(new Set(stations.map(([id]) => id)).size, 9);
  assert.deepEqual(config('r03','4294967295','256','2'), {station:'r03',seed:4294967295,steps:256,scale:2});
  assert.deepEqual(config('integrity','0','8','0.25'), {station:'integrity',seed:0,steps:8,scale:0.25});
  for (const args of [['other','0','8','1'],['r01','4294967296','8','1'],['r03','0','257','1'],
      ['r01','0','7','1'],['r01','0','8','2.01'],['r01','1e-3','8','1'],['r01','','8','1']]) {
    assert.throws(() => config(...args));
  }
});

test('only bound finite model result data reach charts', () => {
  const valid = {station:'r01',classification:'synthetic',series:{first:[1,2],second:[3,4]},metrics:{variance:1},
    limitations:'Not biology',receipt:{model:'v1'},guardian:{decision:'admitted'}};
  assert.equal(parseResult(valid,'r01'),valid);
  for (const invalid of [{...valid,series:{x:[1], y:[1,2]}}, {...valid,series:{x:[Infinity]}},
      {...valid,station:'r02'}, {...valid,receipt:undefined,classification:''}]) {
    assert.throws(() => parseResult(invalid,'r01'));
  }
});

test('chart points share a finite coordinate map', () => {
  assert.deepEqual(plot([[2,2]]), ['24.00,91.00 776.00,91.00']);
  assert.deepEqual(plot([[0,2], [1,1]]), ['24.00,166.00 776.00,16.00','24.00,91.00 776.00,91.00']);
  assert.doesNotMatch(plot([[Number.MAX_VALUE,-Number.MAX_VALUE]])[0], /NaN|Infinity/);
});

test('pane accepts records from wrapped or bare arrays without HTML interpretation', () => {
  assert.deepEqual(rows({history:[{title:'<em>fixture</em>'},false]}, 'history'), [{title:'<em>fixture</em>'}]);
  assert.deepEqual(rows([{name:'a'}], 'models'), [{name:'a'}]);
  assert.throws(() => rows({wrong:[]}, 'evidence'));
});
