UPDATE dipendente
SET stipendio = stipendio * %s
WHERE data_di_assunzione >= %s AND data_di_assunzione <= %s