/**
 * Único contacto con Flutter. El juego solo informa del tiempo: el UUID, el
 * guardado y la sincronización pertenecen a la app.
 */
const channel = globalThis.TrineoApp; // lo inyecta el WebView

export const insideApp = Boolean(channel);

function send(message) {
  channel?.postMessage(JSON.stringify(message));
}

export const exit = () => send({ type: 'exit' });

/** Termina cuando Flutter confirma que la vuelta ya está en SQLite. */
export function saveLap(lapMs) {
  if (!channel) return Promise.reject(new Error('sin app'));
  return new Promise((resolve, reject) => {
    globalThis.onLapSaved = (ok) => (ok ? resolve() : reject(new Error('no se guardó')));
    send({ type: 'lap', lapMs });
  });
}
