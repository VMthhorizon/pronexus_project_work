SELECT emp.id_dipendente, emp.nome, emp.cognome, emp.stipendio, d.reparto
FROM dipendente AS emp
LEFT JOIN dipartimento AS d
    ON emp.id_dipartimento = d.id_dipartimento
WHERE emp.cognome ILIKE %s
ORDER BY emp.id_dipendente;