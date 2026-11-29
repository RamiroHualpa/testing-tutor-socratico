// auditar_cuenta.js — revisa TODAS las conversaciones de la cuenta de prueba en una comisión.
// Se inyecta con javascript_tool en cualquier página de la plataforma (con la sesión del
// alumno de prueba). Define window.AUD con dos funciones; el resultado ya viene saneado para el
// visor de Claude in Chrome ("=" -> "＝", corchetes -> ⟦ ⟧) y en trozos cortos.
//
//   await AUD.plantillas(comisionId, { palabras: 8, minEpisodios: 3, max: 15 })
//       Busca frases del tutor (secuencias de N palabras) que se repiten casi iguales en
//       varios episodios distintos: respuestas de plantilla que el tutor dispara fuera de
//       contexto. No necesita saber qué frase buscar.
//
//   await AUD.buscar(comisionId, 'expresión regular', { max: 6, episodios: [ids] })
//       Cuenta y cita los mensajes del tutor que cumplen la expresión (para verificar un
//       hallazgo contra la conversación guardada en el servidor, no contra el registro).
(() => {
  const SAFE = s => String(s ?? '').replace(/=/g, '＝').replace(/\[/g, '⟦').replace(/\]/g, '⟧');
  const norm = t => t.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[`*_>#"“”'’()¿?¡!.,;:]/g, ' ').replace(/\s+/g, ' ').trim();

  async function episodios(comisionId, ids) {
    let lista = ids;
    if (!lista) {
      const r = await fetch('/api/v1/analytics/student/me/episodes?comision_id=' + comisionId);
      lista = ((await r.json()).episodes || []).map(e => e.episode_id);
    }
    const out = [];
    for (const id of lista) {
      const ep = await (await fetch('/api/v1/episodes/' + id)).json();
      out.push({ id, ejercicio: ep.ejercicio_orden, msgs: (ep.messages || []) });
    }
    return out;
  }

  async function plantillas(comisionId, opt = {}) {
    const N = opt.palabras || 8, MIN = opt.minEpisodios || 3, MAX = opt.max || 15;
    const eps = await episodios(comisionId, opt.episodios);
    const donde = new Map(); // ngrama -> Set(episodio)
    const ejemplo = new Map();
    let nTut = 0;
    for (const ep of eps) {
      const vistos = new Set();
      for (const m of ep.msgs) {
        if (m.role === 'user') continue;
        nTut++;
        const w = norm(m.content).split(' ');
        for (let i = 0; i + N <= w.length; i++) {
          const g = w.slice(i, i + N).join(' ');
          if (vistos.has(g)) continue;
          vistos.add(g);
          if (!donde.has(g)) { donde.set(g, new Set()); ejemplo.set(g, m.content); }
          donde.get(g).add(ep.id);
        }
      }
    }
    // N-gramas frecuentes, agrupados por el conjunto de episodios donde aparecen. Dentro de cada
    // grupo se reconstruye la frase completa uniendo los n-gramas consecutivos de un mensaje.
    const frecuentes = [...donde.entries()].filter(([, s]) => s.size >= MIN);
    const grupos = new Map();
    for (const [g, s] of frecuentes) {
      const firma = [...s].sort().join(',');
      if (!grupos.has(firma)) grupos.set(firma, { n: s.size, ep: [...s][0], gramas: new Set() });
      grupos.get(firma).gramas.add(g);
    }
    const frases = [];
    for (const { n, ep, gramas } of grupos.values()) {
      const msgs = eps.find(x => x.id === ep).msgs.filter(m => m.role !== 'user');
      for (const m of msgs) {
        const w = norm(m.content).split(' ');
        let i = 0;
        while (i + N <= w.length) {
          if (!gramas.has(w.slice(i, i + N).join(' '))) { i++; continue; }
          let j = i;
          while (j + 1 + N <= w.length && gramas.has(w.slice(j + 1, j + 1 + N).join(' '))) j++;
          frases.push({ n, frase: w.slice(i, j + N).join(' ') });
          i = j + N;
        }
      }
    }
    const vistas = new Set();
    const filas = frases.sort((a, b) => b.n - a.n || b.frase.length - a.frase.length)
      .filter(f => (vistas.has(f.frase) ? false : vistas.add(f.frase)))
      .filter((f, k, arr) => !arr.slice(0, k).some(o => o.frase.includes(f.frase)))
      .slice(0, MAX)
      .map(f => `${f.n} ep · «${f.frase}»`);
    return SAFE(`Episodios: ${eps.length} · mensajes del tutor: ${nTut} · frases repetidas (${N}+ palabras) en ${MIN}+ episodios: ${filas.length}\n` + filas.join('\n'));
  }

  async function buscar(comisionId, patron, opt = {}) {
    const re = new RegExp(patron, 'i');
    const eps = await episodios(comisionId, opt.episodios);
    let n = 0; const en = new Set(); const citas = [];
    for (const ep of eps) {
      ep.msgs.forEach((m, i) => {
        if (m.role === 'user') return;
        const mm = m.content.match(re);
        if (!mm) return;
        n++; en.add(ep.id);
        if (citas.length < (opt.max || 6)) citas.push(`${ep.id.slice(0, 8)} #${i + 1}: …${m.content.slice(Math.max(0, mm.index - 90), mm.index + 130).replace(/\n/g, ' ')}…`);
      });
    }
    return SAFE(`/${patron}/ → ${n} mensajes del tutor en ${en.size} de ${eps.length} episodios\n` + citas.join('\n'));
  }

  window.AUD = { plantillas, buscar };
  return 'auditar_cuenta listo: AUD.plantillas, AUD.buscar';
})();
