SELECT d.reparto, emp.nome, emp.cognome
FROM dipartimento AS d
LEFT JOIN dipendente AS emp
    ON d.id_dipartimento = emp.id_dipartimento
WHERE d.reparto = %s;