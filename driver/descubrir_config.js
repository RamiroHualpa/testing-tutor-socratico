// descubrir_config.js — arma la configuración de una comisión (TPs y ejercicios)
// Uso: abrir en Chrome la página del curso (https://tutor.active-ia.com/curso/<comision_id>)
// con la sesión del alumno de prueba, y pasar este archivo completo a javascript_tool.
// Devuelve el JSON listo para guardar como kit/config/<materia>.json
// (el "=" se reemplaza por "＝" en la salida; no hay ninguno en el JSON esperado).
(async () => {
  const comision = (location.pathname.match(/curso\/([0-9a-f-]{36})/) || [])[1];
  if (!comision) return 'Abrí primero la página del curso: /curso/<comision_id>';
  const get = async p => (await fetch(p)).json();
  const unidades = await get('/api/v1/unidades?comision_id=' + comision);
  const tpsResp = await get('/api/v1/tareas-practicas?comision_id=' + comision);
  const tps = Array.isArray(tpsResp) ? tpsResp : (tpsResp.data || []);
  const uArr = Array.isArray(unidades) ? unidades : (unidades.data || []);
  const out = { plataforma: location.origin, url_curso: location.href, comision_id: comision, tps: [] };
  for (const tp of tps.sort((a, b) => String(a.codigo).localeCompare(String(b.codigo)))) {
    const ejs = await get('/api/v1/tareas-practicas/' + tp.id + '/ejercicios');
    out.tps.push({
      codigo: tp.codigo,
      titulo: tp.titulo,
      unidad: (uArr.find(u => u.id === tp.unidad_id) || {}).titulo || tp.unidad_id,
      tarea_id: tp.id,
      lenguaje: tp.language,
      ejercicios: ejs.sort((a, b) => a.orden - b.orden).map(e => ({ orden: e.orden, titulo: e.ejercicio.titulo, ejercicio_id: e.ejercicio_id }))
    });
  }
  return JSON.stringify(out, null, 2).replace(/=/g, '＝');
})();
