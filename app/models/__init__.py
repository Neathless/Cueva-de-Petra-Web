"""
Capa MODELO: única parte del sistema que escribe SQL.

Regla de oro: todos los valores que vienen del usuario viajan como
parámetros (%s) separados del SQL. Nunca se arma SQL con f-strings ni con
concatenación de datos del usuario (prevención de inyección SQL).
"""
