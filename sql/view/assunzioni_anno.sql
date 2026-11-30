CREATE OR REPLACE VIEW v_assunzioni_anno AS
SELECT
    EXTRACT(YEAR FROM data_di_assunzione)::int AS anno,
    COUNT(*) AS totale_assunzioni
FROM dipendente
WHERE data_di_assunzione IS NOT NULL
GROUP BY EXTRACT(YEAR FROM data_di_assunzione)
ORDER BY anno;