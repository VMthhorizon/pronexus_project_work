SELECT d.reparto, COALESCE(ROUND(AVG(emp.stipendio)::numeric, 2), 0) AS media_stipendio
FROM dipartimento AS d
LEFT JOIN dipendente AS emp
    ON d.id_dipartimento = emp.id_dipartimento
GROUP BY d.reparto
ORDER BY d.reparto;