CREATE OR REPLACE VIEW v_distribuzione_reparto AS
SELECT
    id_dipartimento,
    COUNT(*) AS totale_dipendenti
FROM dipendente
GROUP BY id_dipartimento
ORDER BY id_dipartimento;