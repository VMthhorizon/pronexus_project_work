SELECT emp.id_dipendente, emp.nome, emp.cognome, d.reparto
FROM dipendente AS emp
LEFT JOIN dipartimento AS d
    ON emp.id_dipartimento = d.id_dipartimento
ORDER BY d.reparto, emp.id_dipendente;