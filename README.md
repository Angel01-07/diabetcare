# DiabetCare (Python)

Proyecto Final – Programación de Computadoras (UTP, ciclo 2026-2)
Autor: Reyes Palomino, Angel Jose Fabian (U24202003) · Docente: Italo Tresierra · Sección 19419

Herramienta **académica y orientativa** (no es un dispositivo médico) que registra pacientes,
clasifica glucosa, temperatura, presión sistólica y HbA1c por umbrales, analiza series de glucosa
con NumPy/Matplotlib y compara una regla de alerta estándar frente a una estricta mediante un
experimento reproducible con datos simulados. Es la reimplementación y ampliación en Python de un
prototipo previo hecho en C.

## Archivos

| Archivo | Descripción |
|---|---|
| `diabetcare.py` | Código fuente completo (funciones modulares, pruebas, experimento, menú). |
| `README.md` | Este documento. |
| `resultados_pruebas.csv` | Matriz de 15 pruebas (esperado vs. obtenido). Se genera al ejecutar. |
| `resultados_experimento_reglas.csv` | Datos crudos del experimento (20 repeticiones). Se genera al ejecutar. |
| `evolucion_glucosa_diabetcare.png` | Gráfico de la serie de glucosa. Se genera al ejecutar. |
| `comparacion_reglas_diabetcare.png` | Gráfico de barras del experimento. Se genera al ejecutar. |

## Requisitos

- Python 3.10 o superior (probado con Python 3.12.7).
- Librerías: `numpy` y `matplotlib`.

```bash
pip install numpy matplotlib
```

El resto de módulos (`csv`, `hashlib`, `math`, `time`, `getpass`) vienen con Python.

## Cómo ejecutar

### Modo demo (por defecto, sin teclado, ~1 segundo)

```bash
python diabetcare.py
```

Hace, en orden: registra 2 pacientes demo, ejecuta las 15 pruebas, analiza la serie de glucosa
`[98, 145, 65, 186, 255, 124, 110, 138]`, ejecuta el experimento y muestra los dos gráficos.
Los archivos CSV y PNG se guardan en la carpeta de trabajo.

### Modo menú (interactivo)

Cambiar en `diabetcare.py` la línea `MODO_EJECUCION = "demo"` por `"menu"`, o ejecutar:

```bash
python -c "import diabetcare; diabetcare.main('menu')"
```

Credenciales de demostración: usuario `juan`, contraseña `juanayjuan` (3 intentos máximo).
El código de miembro para la opción de pago es `123`.

### Google Colab

1. Subir `diabetcare.py` al panel de archivos de Colab.
2. En una celda: `%run diabetcare.py` (modo demo).
3. Para el menú: `import diabetcare; diabetcare.main("menu")`.

## Menú principal

1. Registrar paciente · 2. Ver pacientes · 3. Evaluar signos clínicos · 4. Historial de evaluaciones
5. Contactos de emergencia · 6. Dispositivos conectados (simulado) · 7. Pago / membresía
8. Analizar serie de glucosa y graficar · 9. Asistente orientativo
10. Experimento regla estándar vs. estricta · 11. Matriz de pruebas · 12. Salir

## Resultados esperados en modo demo

- `15/15 pruebas correctas`.
- Serie de glucosa: media 140.12, mediana 131.0, desviación estándar 54.68, mínimo 65.0,
  máximo 255.0, 1 episodio de hipoglucemia y 1 de hiperglucemia severa.
- Experimento (semilla 42): 67.31 % de pacientes simulados con alerta con la regla estándar
  frente a 77.45 % con la regla estricta (+10.14 puntos porcentuales).

## Reproducibilidad

- Los números aleatorios usan `np.random.default_rng(42)`: la misma semilla produce los mismos datos.
- Todos los datos del experimento y de la serie son **simulados**; no son evidencia clínica.

## Limitaciones

- No diagnostica ni reemplaza el criterio de un profesional de la salud.
- La presión arterial se evalúa solo con la sistólica.
- Los dispositivos Bluetooth se simulan; no hay conexión a hardware real.
- Los registros viven solo en memoria durante la sesión.
