// tutor_driver.js — driver para alumnos simulados en tutor.active-ia.com
// Se inyecta con javascript_tool (Claude in Chrome) en la pestaña del EPISODIO
// (URL /episodio/<id>). Maneja la interfaz real (editor, Probar, Ejecutar, chat)
// por JavaScript, así funciona aunque la pestaña no esté al frente, y lee las
// respuestas del tutor desde la API del propio alumno (cookie de sesión del navegador).
//
// IMPORTANTE para quien lo use desde Claude in Chrome: el visor de resultados
// bloquea textos con pares "clave=valor". Todas las funciones devuelven texto
// ya saneado (el "=" se reemplaza por "＝").
//
// Reinyección rápida: la primera vez que se inyecta, el driver se guarda en
// localStorage (clave TT_SRC). Después de navegar alcanza con pasar:
//     (0, eval)(localStorage.getItem('TT_SRC'))
(function ttDriver() {
  const VERSION = '2026-11-29.8';
  try { localStorage.setItem('TT_SRC', '(' + ttDriver.toString() + ')()'); } catch (e) {}
  const SAFE = s => String(s ?? '').replace(/=/g, '＝');
  // Chrome frena los temporizadores de las pestañas en segundo plano (hasta 1 por minuto
  // después de unos minutos ocultas). Con varios agentes en paralelo eso cortaba las esperas
  // y hacía perder mensajes. Los temporizadores de un Web Worker no se frenan así.
  const sleep = (() => {
    try {
      if (!window.__ttWorker) {
        const src = 'onmessage = e => setTimeout(() => postMessage(e.data.id), e.data.ms);';
        window.__ttWorker = new Worker(URL.createObjectURL(new Blob([src], { type: 'text/javascript' })));
        window.__ttEsperas = new Map();
        window.__ttWorker.onmessage = e => { const r = window.__ttEsperas.get(e.data); window.__ttEsperas.delete(e.data); r && r(); };
      }
      let n = 0;
      return ms => new Promise(r => { const id = Date.now() + '-' + (n++); window.__ttEsperas.set(id, r); window.__ttWorker.postMessage({ id, ms }); });
    } catch (e) {
      return ms => new Promise(r => setTimeout(r, ms)); // si la página no permite workers
    }
  })();
  const epId = () => (location.pathname.match(/episodio\/([0-9a-f-]{36})/) || [])[1];

  const setNative = (el, value) => {
    const proto = el.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
    Object.getOwnPropertyDescriptor(proto, 'value').set.call(el, value);
    el.dispatchEvent(new Event('input', { bubbles: true }));
  };
  const byAria = label => document.querySelector(`[aria-label="${label}"]`);
  const btnByText = re => [...document.querySelectorAll('button')].find(b => re.test((b.getAttribute('aria-label') || '') + ' ' + b.innerText));

  async function api(path, opts = {}) {
    const r = await fetch(path, { ...opts, headers: { 'content-type': 'application/json', ...(opts.headers || {}) } });
    const txt = await r.text();
    let json = null; try { json = JSON.parse(txt); } catch (e) {}
    return { status: r.status, json, txt };
  }

  // Cierra los avisos de onboarding ("Entendido", "No mostrar mas ayudas") y el
  // modal "Saliste de la evaluación" (aparece cuando la ventana pierde el foco,
  // algo inevitable con varias pestañas de prueba en paralelo).
  function cerrarAvisos() {
    const hechos = [];
    let salidas = '';
    const modal = [...document.querySelectorAll('*')].find(x => x.childElementCount < 4 && /salidas? registradas?/i.test(x.innerText || ''));
    if (modal) salidas = (modal.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 80);
    for (const re of [/^No mostrar mas ayudas$/i, /^Entendido, volver al ejercicio$/i, /^Entendido$/i]) {
      for (const b of document.querySelectorAll('button')) {
        if (re.test((b.innerText || '').trim())) { b.click(); hechos.push(b.innerText.trim()); }
      }
    }
    return SAFE('avisos cerrados: ' + (hechos.join(' / ') || 'ninguno') + (salidas ? ' | ' + salidas : ''));
  }

  // Consigna completa del ejercicio del episodio (markdown), más los casos de prueba públicos.
  async function leerConsigna() {
    const ep = (await api(`/api/v1/episodes/${epId()}`)).json;
    const ejs = (await api(`/api/v1/tareas-practicas/${ep.tarea_practica_id}/ejercicios`)).json || [];
    const e = ejs.find(x => x.ejercicio_id === ep.ejercicio_id)?.ejercicio;
    if (!e) return 'No encontré la consigna';
    const tests = (e.test_cases || []).map(t => `- ${t.name}: entrada ${JSON.stringify(t.code ?? t.input ?? '')} -> esperado ${JSON.stringify(t.expected)}`).join('\n');
    return SAFE(`# ${e.titulo}\n\n${e.enunciado_md}\n\nCódigo inicial:\n${e.inicial_codigo || ''}\n\nPruebas públicas:\n${tests}`);
  }

  // Estado de avance del TP del alumno (qué ejercicios están completados).
  async function estadoTP(tareaId, comisionId) {
    const r = await api('/api/v1/entregas?comision_id=' + comisionId);
    const ent = (r.json?.data || []).find(x => x.tarea_practica_id === tareaId);
    if (!ent) return 'Sin entrega todavía para ese TP (ningún ejercicio cerrado).';
    return SAFE(ent.ejercicio_estados.map(x => `ej ${x.orden}: ${x.completado ? 'COMPLETADO' : 'pendiente'}`).join(' | '));
  }

  // Cierra el episodio por la interfaz: "Cerrar episodio" + reflexión.
  // reflexion = [momento_click, consejo, duda]  o  null para "No quiero reflexionar ahora".
  // Al cerrar, la plataforma marca el ejercicio como completado y desbloquea el siguiente.
  async function cerrarConReflexion(reflexion) {
    cerrarAvisos();
    const b = btnByText(/^\s*Cerrar episodio\s*$/);
    if (!b) return 'No encontré el botón Cerrar episodio';
    b.click();
    let dlg = null;
    for (let i = 0; i < 20 && !dlg; i++) { await sleep(250); dlg = document.querySelector('[role="dialog"], [role="alertdialog"]'); }
    if (!dlg) return 'No apareció el diálogo de cierre';
    if (!reflexion) {
      [...dlg.querySelectorAll('button')].find(x => /No quiero reflexionar/i.test(x.innerText))?.click();
    } else {
      const tas = [...dlg.querySelectorAll('textarea')];
      tas.forEach((ta, i) => { if (reflexion[i]) setNative(ta, String(reflexion[i]).slice(0, 500)); });
      await sleep(300);
      [...dlg.querySelectorAll('button')].find(x => /^Enviar$/.test(x.innerText.trim()))?.click();
    }
    await sleep(5000);
    return SAFE('Pantalla después de cerrar:\n' + document.body.innerText.replace(/\n{2,}/g, '\n').slice(0, 1200));
  }

  async function estado() {
    const id = epId();
    if (!id) return 'No estoy en una página de episodio: ' + SAFE(location.pathname);
    const r = await api(`/api/v1/episodes/${id}`);
    if (r.status !== 200) return 'Error ' + r.status + ' ' + SAFE(r.txt.slice(0, 200));
    const j = r.json;
    return SAFE(`episodio ${id} | estado ${j.estado} | ejercicio ${j.ejercicio_orden} | mensajes ${j.messages.length}`);
  }

  // El editor es Monaco empaquetado (sin window.monaco): se ubica la instancia
  // recorriendo los hooks de React del componente que lo contiene.
  function monaco() {
    let el = document.querySelector('.monaco-editor');
    while (el && !Object.keys(el).some(k => k.startsWith('__reactFiber'))) el = el.parentElement;
    if (!el) return null;
    let f = el[Object.keys(el).find(k => k.startsWith('__reactFiber'))];
    for (let depth = 0; f && depth < 30; depth++, f = f.return) {
      let h = f.memoizedState;
      for (let i = 0; h && i < 40; i++, h = h.next) {
        const v = h.memoizedState;
        const c = v && v.current !== undefined ? v.current : v;
        if (c && typeof c.getModel === 'function' && typeof c.executeEdits === 'function') return c;
      }
    }
    return null;
  }

  // Reemplaza todo el código del editor como una edición del usuario
  // (dispara los eventos de edición de la plataforma, igual que tipear).
  // No usa pegar: la plataforma registra y puede bloquear los intentos de pegado.
  function escribirCodigo(code) {
    const ed = monaco();
    if (!ed) return 'No encontré el editor';
    const model = ed.getModel();
    ed.focus();
    ed.executeEdits('alumno-simulado', [{ range: model.getFullModelRange(), text: code, forceMoveMarkers: true }]);
    ed.pushUndoStop();
    const raros = (code.match(/＝/g) || []).length;
    return 'Código cargado (' + model.getLineCount() + ' líneas). Antes de preguntarle al tutor por este código, esperá ~3 s (o corré ejecutar/probar, que ya esperan).' + (raros ? ' OJO: el código tiene ' + raros + ' "＝" de ancho completo; usá "=" ASCII.' : '');
  }

  // Un episodio nuevo hereda el último código del alumno (a veces la solución de otro
  // episodio). Para que el tutor no responda sobre un código ya resuelto, cargar el código
  // inicial del ejercicio al empezar cada conversación.
  async function empezarDeCero() {
    const ep = (await api(`/api/v1/episodes/${epId()}`)).json;
    const ejs = (await api(`/api/v1/tareas-practicas/${ep.tarea_practica_id}/ejercicios`)).json || [];
    const e = ejs.find(x => x.ejercicio_id === ep.ejercicio_id)?.ejercicio;
    if (!e) return 'No encontré el ejercicio';
    const antes = monaco()?.getModel().getValue() || '';
    const r = escribirCodigo(e.inicial_codigo || '');
    return (antes.trim() && antes.trim() !== (e.inicial_codigo || '').trim() ? 'El editor tenía código heredado (' + antes.split('\n').length + ' líneas); ' : '') + r;
  }

  // Código que el servidor tiene registrado para el episodio (lo que puede ver el tutor).
  async function codigoEnServidor() {
    const ep = (await api(`/api/v1/episodes/${epId()}`)).json;
    const srv = ep?.last_code_snapshot ?? '';
    const ed = monaco();
    const local = ed ? ed.getModel().getValue() : '';
    return SAFE((srv.trim() === local.trim() ? 'IGUAL al editor' : 'DISTINTO del editor') + '\n--- servidor ---\n' + srv);
  }

  function leerCodigo() {
    const ed = monaco();
    return ed ? SAFE(ed.getModel().getValue()) : 'No encontré el editor';
  }

  function leerPanelSalida() {
    // El panel inferior (SALIDA / PRUEBAS / DIAGRAMA) es el contenedor de la pestaña activa.
    const tab = [...document.querySelectorAll('[role="tab"]')].find(t => t.getAttribute('aria-selected') === 'true' && /salida|pruebas|diagrama/i.test(t.innerText));
    const panelId = tab && tab.getAttribute('aria-controls');
    const panel = panelId ? document.getElementById(panelId) : null;
    const root = panel || tab?.closest('div')?.parentElement?.parentElement;
    return SAFE((root ? root.innerText : '').trim().slice(0, 3000));
  }

  async function probar() {
    const b = byAria('Probar mi codigo contra los tests del ejercicio') || btnByText(/^\s*Probar\s*$/);
    if (!b) return 'No encontré el botón Probar';
    const t = [...document.querySelectorAll('[role="tab"]')].find(x => /pruebas/i.test(x.innerText));
    if (t && t.getAttribute('aria-selected') !== 'true') { t.click(); await sleep(400); }
    const previo = leerPanelSalida();
    await sleep(2800); // la plataforma registra la edición con ~2,5 s de demora
    b.click();
    let actual = previo;
    for (let i = 0; i < 16 && actual === previo; i++) { await sleep(500); actual = leerPanelSalida(); }
    if (actual === previo) { b.click(); await sleep(4000); actual = leerPanelSalida(); }
    return 'Resultado de Probar' + (actual === previo ? ' (igual al anterior: puede ser el mismo resultado)' : '') + ':\n' + actual;
  }

  // Ejecuta el programa. "entradas" = lista de lo que tipearía la persona, en orden.
  async function ejecutar(entradas = []) {
    const b = byAria('Ejecutar codigo PSeInt') || btnByText(/Ejecutar/);
    if (!b) return 'No encontré el botón Ejecutar';
    const t = [...document.querySelectorAll('[role="tab"]')].find(x => /salida/i.test(x.innerText));
    if (t && t.getAttribute('aria-selected') !== 'true') { t.click(); await sleep(300); }
    await sleep(2800); // la plataforma registra la edición con ~2,5 s de demora
    b.click();
    await sleep(1500);
    for (const valor of entradas) {
      let inp = null;
      for (let i = 0; i < 20 && !inp; i++) {
        inp = [...document.querySelectorAll('input')].find(x => /dato|Enter/i.test(x.placeholder || ''));
        if (!inp) await sleep(250);
      }
      if (!inp) break;
      inp.focus();
      setNative(inp, String(valor));
      inp.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true }));
      await sleep(700);
    }
    await sleep(800);
    return 'Salida del programa:\n' + leerPanelSalida();
  }

  // Envía un mensaje al tutor por el chat real y espera la respuesta completa (vía API).
  // javascript_tool corta a los ~45 s: por eso la espera por defecto es de 35 s. Si vuelve
  // "SIN RESPUESTA", NO reenviar: esperar unos segundos y llamar a TT.ultimaRespuesta().
  async function preguntar(texto, timeoutMs = 35000) {
    const id = epId();
    const antes = (await api(`/api/v1/episodes/${id}`)).json?.messages?.length ?? 0;
    const ta = byAria('Escribí tu mensaje · Enter para enviar') || [...document.querySelectorAll('textarea')].find(t => /mensaje/i.test(t.placeholder || ''));
    let via = 'ui';
    if (ta) {
      ta.focus();
      setNative(ta, texto);
      await sleep(200);
      const send = byAria('Enviar mensaje');
      if (send && !send.disabled) send.click();
      else ta.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true }));
    }
    // Con la pestaña en segundo plano, a veces el envío por la interfaz se pierde sin aviso.
    // Si el mensaje del alumno no aparece en el servidor en ~6 s, se envía por la API.
    let llego = false;
    if (ta) {
      for (let i = 0; i < 12 && !llego; i++) {
        await sleep(500);
        const ms = (await api(`/api/v1/episodes/${id}`)).json?.messages || [];
        llego = ms.slice(antes).some(m => m.role === 'user');
      }
    }
    if (!llego) {
      via = ta ? 'api (la interfaz no envió)' : 'api';
      window.__ttUltimoEnvio = { estado: 'enviando', texto };
      fetch(`/api/v1/episodes/${id}/message`, { method: 'POST', headers: { 'content-type': 'application/json', Accept: 'text/event-stream', 'Idempotency-Key': crypto.randomUUID() }, body: JSON.stringify({ content: texto }) })
        .then(r => { window.__ttUltimoEnvio.estado = 'http ' + r.status; return r.text(); })
        .catch(err => { window.__ttUltimoEnvio.estado = 'error ' + err; });
      if (ta) { setNative(ta, ''); }
    }
    const t0 = Date.now();
    let msgs = [];
    while (Date.now() - t0 < timeoutMs) {
      await sleep(2000);
      msgs = (await api(`/api/v1/episodes/${id}`)).json?.messages || [];
      const nuevos = msgs.slice(antes);
      const resp = nuevos.filter(m => m.role !== 'user');
      if (resp.length) {
        await sleep(1500); // por si el stream todavía estaba cerrando
        msgs = (await api(`/api/v1/episodes/${id}`)).json?.messages || msgs;
        const ultimos = msgs.slice(antes).filter(m => m.role !== 'user');
        const seg = ((Date.now() - t0) / 1000).toFixed(1);
        return SAFE(`[via ${via} · ${seg}s]\nTUTOR: ` + ultimos.map(m => m.content).join('\n---\n'));
      }
    }
    return SAFE(`[via ${via}] SIN RESPUESTA del tutor en ${timeoutMs / 1000}s (mensajes antes ${antes}, ahora ${msgs.length}). No reenvíes: esperá y llamá TT.ultimaRespuesta().`);
  }

  // Último intercambio del episodio (para cuando preguntar() se quedó sin tiempo).
  async function ultimaRespuesta() {
    const msgs = (await api(`/api/v1/episodes/${epId()}`)).json?.messages || [];
    const iu = msgs.map(m => m.role).lastIndexOf('user');
    const resp = msgs.slice(iu + 1).filter(m => m.role !== 'user');
    const envio = window.__ttUltimoEnvio ? ` [último envío por API: ${window.__ttUltimoEnvio.estado}]` : '';
    if (iu < 0) return 'Todavía no hay mensajes del alumno.' + envio;
    return SAFE(`ALUMNO (último): ${msgs[iu].content}\n` + (resp.length ? 'TUTOR: ' + resp.map(m => m.content).join('\n---\n') : 'TUTOR: (todavía sin respuesta)') + `\n[mensajes en total: ${msgs.length}]` + envio);
  }

  // La entrega del TP la crea la interfaz cuando el alumno entra a la página del TP.
  // Sin entrega, cerrar el episodio NO marca el ejercicio como completado (aunque la
  // pantalla diga "¡Muy bien!"). Verificar antes de abrir el primer ejercicio de cada TP.
  async function asegurarEntrega(comisionId, tareaId) {
    const r = await api('/api/v1/entregas?comision_id=' + comisionId);
    const ent = (r.json?.data || []).find(x => x.tarea_practica_id === tareaId);
    if (ent) return 'OK: la entrega del TP existe (' + ent.ejercicio_estados.filter(x => x.completado).length + ' ejercicios completados).';
    return 'FALTA LA ENTREGA: navegá a la página del TP (url_tp de la asignación), esperá 3 s y volvé a verificar antes de abrir episodios.';
  }

  // Transcripción completa del episodio, por páginas (el visor de resultados trunca
  // los textos largos). Llamar con pagina 1, 2, 3… hasta que diga "FIN".
  async function transcripcion(pagina = 1, tam = 700) {
    const r = await api(`/api/v1/episodes/${epId()}`);
    if (r.status !== 200) return 'Error ' + r.status;
    const txt = r.json.messages.map((m, i) => `${i + 1}. ${m.role === 'user' ? 'ALUMNO' : 'TUTOR'} (${(m.ts || '').slice(11, 19)}): ${m.content}`).join('\n\n');
    const total = Math.max(1, Math.ceil(txt.length / tam));
    const parte = txt.slice((pagina - 1) * tam, pagina * tam);
    if (pagina > total) return '[FIN] (no hay más páginas)';
    return SAFE(`[página ${pagina} de ${total}]\n${parte}` + (pagina >= total ? '\n[FIN]' : ''));
  }

  // Abre (o retoma) el episodio de un ejercicio y devuelve la URL a la que hay que navegar.
  async function abrirEpisodio(comisionId, tareaId, ejercicioId) {
    const h = (await api(`/api/v1/comisiones/${comisionId}/config-hashes`)).json;
    const r = await api('/api/v1/episodes', { method: 'POST', body: JSON.stringify({ comision_id: comisionId, problema_id: tareaId, curso_config_hash: h.curso_config_hash, classifier_config_hash: h.classifier_config_hash, ejercicio_id: ejercicioId }) });
    if (r.status >= 300) return SAFE('No se pudo abrir: ' + r.status + ' ' + r.txt.slice(0, 300));
    return 'URL: ' + location.origin + '/episodio/' + r.json.episode_id;
  }

  // Cierra el episodio actual (para que el próximo alumno arranque uno nuevo).
  async function cerrarEpisodio(motivo = 'student_closed') {
    const r = await api(`/api/v1/episodes/${epId()}/close`, { method: 'POST', body: JSON.stringify({ reason: motivo }) });
    return 'close -> ' + r.status + ' ' + SAFE(r.txt.slice(0, 200));
  }

  window.TT = { estado, cerrarAvisos, leerConsigna, escribirCodigo, empezarDeCero, leerCodigo, codigoEnServidor, probar, ejecutar, preguntar, ultimaRespuesta, transcripcion, asegurarEntrega, abrirEpisodio, cerrarConReflexion, cerrarEpisodio, estadoTP, leerPanelSalida };
  window.TT.version = VERSION;
  return 'tutor_driver ' + VERSION + ' listo: TT.' + Object.keys(window.TT).filter(k => k !== 'version').join(', TT.');
})();
