-- Impacto atribuible a cada fiesta (diferencias en diferencias) sobre las pernoctaciones hoteleras,
-- con el diseño físico del grupo (el evento va en el hecho: id_evento = ciudad sede, mes de la fiesta).
-- Variación = mes de la fiesta frente al mes anterior; impacto = variación sede - variación control.
-- Se excluyen las ediciones en las que alguno de esos meses tiene una incidencia COVID.
USE db_eventos;
WITH f AS (                       -- mes de la fiesta en la ciudad sede (solo ediciones celebradas)
  SELECT DISTINCT id_evento, id_tiempo, id_ciudad FROM HECHO_DEMANDA_HOTELERA WHERE id_evento IS NOT NULL),
obs AS (                          -- 4 observaciones por edición: sede/control x fiesta/referencia
  SELECT f.id_evento, c.id_ciudad,
         CASE WHEN c.id_ciudad = f.id_ciudad THEN 'sede' ELSE 'control' END AS rol, p.periodo,
         CASE WHEN p.periodo = 'fiesta' THEN f.id_tiempo
              WHEN MOD(f.id_tiempo, 100) = 1 THEN f.id_tiempo - 89 ELSE f.id_tiempo - 1 END AS id_tiempo
  FROM f CROSS JOIN DIM_CIUDAD c CROSS JOIN (SELECT 'fiesta' AS periodo UNION ALL SELECT 'referencia') p),
v AS (
  SELECT o.id_evento, o.rol, o.periodo, SUM(h.pernoctaciones) AS pern,
         COALESCE(MAX(i.tipo_incidencia = 'COVID'), 0) AS covid
  FROM obs o
  JOIN HECHO_DEMANDA_HOTELERA h ON h.id_tiempo = o.id_tiempo AND h.id_ciudad = o.id_ciudad
  LEFT JOIN DIM_INCIDENCIA i ON i.id_incidencia = h.id_incidencia
  GROUP BY o.id_evento, o.rol, o.periodo),
p AS (
  SELECT id_evento, rol, MAX(covid) AS covid,
         100 * (MAX(CASE WHEN periodo = 'fiesta' THEN pern END) / MAX(CASE WHEN periodo = 'referencia' THEN pern END) - 1) AS var_pct
  FROM v GROUP BY id_evento, rol),
e AS (SELECT id_evento, MAX(covid) AS covid FROM p GROUP BY id_evento)
SELECT d.nombre_evento, COUNT(DISTINCT d.id_evento) AS ediciones,
       ROUND(AVG(CASE WHEN rol = 'sede' THEN var_pct END), 1) AS var_sede_pct,
       ROUND(AVG(CASE WHEN rol = 'control' THEN var_pct END), 1) AS var_control_pct,
       ROUND(AVG(CASE WHEN rol = 'sede' THEN var_pct END) - AVG(CASE WHEN rol = 'control' THEN var_pct END), 1) AS impacto_pp
FROM p JOIN e USING (id_evento) JOIN DIM_EVENTO d USING (id_evento)
WHERE e.covid = 0
GROUP BY d.nombre_evento;
-- Resultado esperado: Fallas 11 ediciones, +3.6 pp · Hogueras de San Juan 10 ediciones, +5.2 pp
