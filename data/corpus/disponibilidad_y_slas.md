# Disponibilidad, nueves y acuerdos de nivel de servicio

> Documento de síntesis elaborado para este proyecto. Fuentes base: Beyer, B., Jones, C., Petoff, J. y Murphy, N. R. (2016). *Site Reliability Engineering: How Google Runs Production Systems*. O'Reilly, capítulos 3 ("Embracing Risk") y 4 ("Service Level Objectives"); Bass, Clements y Kazman (2021), capítulo 4. Ver `FUENTES.md` [1] y [2].

## 1. Disponibilidad como porcentaje y los "nueves"

La disponibilidad se expresa como el porcentaje de tiempo en que un servicio está operativo durante un periodo. Es común nombrarla por la cantidad de nueves: "tres nueves" es 99,9 % y "cinco nueves" es 99,999 %. Cada nueve adicional reduce el tiempo de inactividad permitido a la décima parte.

El tiempo de inactividad anual esperado (downtime) se calcula como (1 − A) × 8760 horas, tomando un año de 365 días. Valores de referencia:

- 99 % (dos nueves): 87,6 horas al año (unos 3,65 días).
- 99,9 % (tres nueves): 8,76 horas al año.
- 99,95 %: 4,38 horas al año.
- 99,99 % (cuatro nueves): 52,56 minutos al año.
- 99,999 % (cinco nueves): 5,26 minutos al año.

Pasar de 99,9 % a 99,99 % no es una mejora del 0,09 %: significa reducir el downtime de casi 9 horas a menos de una hora al año, lo que normalmente exige redundancia, automatización de la recuperación y despliegues sin interrupción.

## 2. MTBF, MTTR y disponibilidad en estado estacionario

La disponibilidad en estado estacionario es A = MTBF / (MTBF + MTTR). El MTBF (tiempo medio entre fallas) mide cada cuánto falla el sistema y el MTTR (tiempo medio de reparación o recuperación) mide cuánto tarda en volver a operar.

Ejemplo: si un servidor falla en promedio cada 1000 horas y tarda 1 hora en recuperarse, A = 1000 / 1001 ≈ 0,999 (tres nueves). Reducir el MTTR a 6 minutos (0,1 h) eleva la disponibilidad a 1000 / 1000,1 ≈ 0,9999. Por eso la detección rápida de fallas y la recuperación automática son tan efectivas como evitar los fallos.

## 3. Disponibilidad compuesta: serie, paralelo y k-de-n

Cuando un sistema depende de varios componentes, su disponibilidad se calcula a partir de la de cada uno, suponiendo fallos independientes.

En serie, el sistema funciona solo si todos los componentes funcionan: A = A1 × A2 × … × An. La disponibilidad en serie siempre es menor que la del componente más débil. Un sistema con balanceador (99,99 %), servidor de aplicaciones (99,9 %) y base de datos (99,9 %) en serie tiene A ≈ 0,9979, es decir, unas 18,4 horas de downtime anual.

En paralelo (redundancia), el sistema falla solo si todas las réplicas fallan: A = 1 − (1 − A1) × (1 − A2) × … × (1 − An). Dos réplicas de 99 % en paralelo alcanzan 99,99 %.

En redundancia k-de-n, el sistema funciona si al menos k de n componentes idénticos funcionan. Se modela con la distribución binomial: A = Σ desde i = k hasta n de C(n, i) · a^i · (1 − a)^(n − i). Es el caso de los clústeres con quórum por mayoría (por ejemplo, 2 de 3 o 3 de 5 nodos en algoritmos de consenso como Raft). Con a = 0,99, un quórum 2-de-3 da A ≈ 0,999702.

El agente resuelve estos cálculos con su herramienta propia (src/calculator.py) en lugar de que el modelo de lenguaje los estime.

## 4. SLI, SLO y SLA

Un SLI (Service Level Indicator) es una métrica cuantitativa del nivel de servicio, por ejemplo el porcentaje de peticiones exitosas o la latencia del percentil 99.

Un SLO (Service Level Objective) es el valor objetivo o rango para un SLI durante un periodo, por ejemplo "el 99,9 % de las peticiones exitosas en una ventana de 30 días".

Un SLA (Service Level Agreement) es un contrato explícito o implícito con los usuarios que incluye consecuencias (como reembolsos o créditos) si no se cumplen los SLO. El SLA suele ser menos estricto que el SLO interno para dejar un margen de seguridad.

## 5. Presupuesto de errores (error budget)

El presupuesto de errores es la cantidad de indisponibilidad aceptable que deja un SLO: con un SLO de 99,9 %, el presupuesto es 0,1 % del tiempo o de las peticiones (unos 43 minutos en un mes de 30 días). Mientras quede presupuesto, el equipo puede desplegar cambios y asumir riesgos; si se agota, se priorizan la estabilidad y la confiabilidad sobre las nuevas funcionalidades.

Este enfoque reconoce que el 100 % de disponibilidad no es un objetivo correcto: cada nueve adicional tiene un costo creciente y los usuarios no perciben diferencias por debajo de la disponibilidad de su propia conexión o dispositivo.

## 6. Disponibilidad frente a costo

Aumentar la disponibilidad requiere redundancia (más servidores, más zonas o regiones), monitoreo, automatización y personal de guardia, por lo que el costo crece de forma aproximadamente exponencial con cada nueve. La disponibilidad objetivo debe derivarse del impacto de negocio de una interrupción (pérdidas por hora, penalizaciones contractuales, reputación) y no fijarse arbitrariamente en el valor más alto posible.
