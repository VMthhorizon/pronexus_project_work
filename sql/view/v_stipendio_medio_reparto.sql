CREATE OR REPLACE VIEW v_stipendio_medio_reparto AS
SELECT
    id_dipartimento,
    ROUND(AVG(stipendio)::numeric, 2) AS stipendio_medio
FROM dipendente
WHERE stipendio IS NOT NULL
GROUP BY id_dipartimento
ORDER BY id_dipartimento;