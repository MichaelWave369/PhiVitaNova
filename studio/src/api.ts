const CAP = 2_000_000;
type Endpoint = '/api/run' | '/api/history' | '/api/models' | '/api/evidence';

export async function requestWithBytes(path: Endpoint, method: 'GET' | 'POST' = 'GET', input?: unknown): Promise<{payload: unknown; raw: string}> {
  const response = await fetch(path, {
    method,
    credentials: 'omit',
    redirect: 'error',
    cache: 'no-store',
    signal: AbortSignal.timeout(15_000),
    ...(method === 'POST' ? {headers: {'Content-Type': 'application/json'}, body: JSON.stringify(input)} : {}),
  });
  if (!response.headers.get('content-type')?.toLowerCase().includes('application/json') || !response.body) {
    throw new Error('The local runner did not return JSON. Check that the local application server is running.');
  }
  const reader = response.body.getReader();
  const decoder = new TextDecoder('utf-8', {fatal:true});
  let bytes = 0, text = '';
  try {
    while (true) {
      const packet = await reader.read();
      if (packet.done) break;
      bytes += packet.value.byteLength;
      if (bytes > CAP) throw new Error('The local response exceeded the browser display limit.');
      text += decoder.decode(packet.value, {stream:true});
    }
    text += decoder.decode();
  } catch (error) {
    await reader.cancel().catch(() => undefined);
    throw error;
  } finally {
    reader.releaseLock();
  }
  const payload: unknown = JSON.parse(text);
  if (!response.ok) {
    // Never relay arbitrary response HTML or sensitive server-side exception details.
    const code = typeof payload === 'object' && payload !== null && 'code' in payload &&
      typeof payload.code === 'string' && /^[a-z_]{1,40}$/.test(payload.code) ? ' (' + payload.code + ')' : '';
    throw new Error('Local runner refused the request: HTTP ' + response.status + code + '.');
  }
  return {payload, raw: text};
}

export async function request(path: Endpoint): Promise<unknown> {
  return (await requestWithBytes(path)).payload;
}
