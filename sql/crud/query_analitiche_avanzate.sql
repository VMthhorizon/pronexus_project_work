WITH statistiche_globali AS (
    SELECT PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY stipendio) AS mediana_aziendale
    FROM dipendente
    WHERE stipendio IS NOT NULL
)
SELECT
    e.id_dipendente,
    e.nome,
    e.cognome,
    COALESCE(d.reparto, 'Non assegnato') AS reparto,
    e.stipendio,
    ROUND(AVG(e.stipendio) OVER (PARTITION BY e.id_dipartimento)::numeric, 2) AS media_reparto,
    ROUND((e.stipendio - AVG(e.stipendio) OVER (PARTITION BY e.id_dipartimento))::numeric, 2) AS diff_vs_reparto,
    ROUND(sg.mediana_aziendale::numeric, 2) AS mediana_aziendale,
    RANK() OVER (
        PARTITION BY COALESCE(d.reparto, 'Non assegnato')
        ORDER BY e.stipendio DESC NULLS LAST
    ) AS rank_stipendio_reparto
FROM dipendente AS e
LEFT JOIN dipartimento AS d
    ON e.id_dipartimento = d.id_dipartimento
CROSS JOIN statistiche_globali AS sg
ORDER BY reparto, rank_stipendio_reparto;

SELECT
    COALESCE(d.reparto, 'Non assegnato') AS reparto,
    COUNT(e.id_dipendente) AS num_dipendenti,
    ROUND(AVG(EXTRACT(YEAR FROM AGE(CURRENT_DATE, e.data_di_assunzione)))::numeric, 1) AS anzianita_media_anni,
    ROUND(AVG(e.stipendio)::numeric, 2) AS stipendio_medio,
    MIN(e.stipendio) AS stipendio_minimo,
    MAX(e.stipendio) AS stipendio_massimo
FROM dipendente AS e
LEFT JOIN dipartimento AS d
    ON e.id_dipartimento = d.id_dipartimento
WHERE e.data_di_assunzione IS NOT NULL
GROUP BY COALESCE(d.reparto, 'Non assegnato')
ORDER BY stipendio_medio DESC NULLS LAST;

SELECT
    e.id_dipendente,
    e.nome,
    e.cognome,
    e.id_dipartimento,
    e.data_di_assunzione,
    e.stipendio
FROM dipendente AS e
LEFT JOIN dipartimento AS d
    ON e.id_dipartimento = d.id_dipartimento
WHERE (e.id_dipartimento IS NOT NULL AND d.id_dipartimento IS NULL)
   OR e.stipendio IS NULL
   OR e.data_di_assunzione IS NULL;