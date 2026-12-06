import csv
import hashlib
import math
import time
from getpass import getpass

import matplotlib.pyplot as plt
import numpy as np

MODO_EJECUCION = "demo"

UMBRALES_GLUCOSA = (70.0, 180.0, 250.0)
UMBRAL_GLUCOSA_ESTRICTO = 140.0
UMBRALES_PRESION_SIS = (130, 140, 180)
UMBRALES_HBA1C = (6.5, 7.0, 8.0)
UMBRALES_TEMP = (37.5, 38.0)

RANGO_VALIDEZ_FISICA = {
    "glucosa": (20.0, 700.0),
    "presion_sis": (60, 260),
    "hba1c": (3.0, 20.0),
    "temperatura": (30.0, 44.0),
    "peso": (2.0, 300.0),
    "talla": (0.40, 2.50),
    "edad": (0, 120),
}

TARIFA_BASE_SOLES = 200.50
DESCUENTO_MIEMBRO = 0.20
USUARIO_DEMO = "juan"
HASH_CLAVE_DEMO = "b563e9d0eca0138ca0105068b7b53bb03b0d84ffb468578a5cc2c61cf0c16b84"
CODIGO_MIEMBRO_DEMO = 123

ARCHIVO_PRUEBAS = "resultados_pruebas.csv"
ARCHIVO_EXPERIMENTO = "resultados_experimento_reglas.csv"
ARCHIVO_GRAFICO_SERIE = "evolucion_glucosa_diabetcare.png"
ARCHIVO_GRAFICO_EXPERIMENTO = "comparacion_reglas_diabetcare.png"

pacientes_db = []
contactos_emergencia_db = []
historial_lecturas_db = []
dispositivos_conectados_db = []


def validar_numero(texto, tipo=float, min_val=None, max_val=None):
    texto = str(texto).strip().replace(",", ".")
    nombre = "entero" if tipo is int else "numérico"
    try:
        valor = tipo(texto)
    except ValueError:
        raise ValueError(f"Entrada inválida. Se esperaba un dato {nombre}.") from None
    if tipo is float and not math.isfinite(valor):
        raise ValueError("Entrada inválida. El valor debe ser finito.")
    if min_val is not None and valor < min_val:
        raise ValueError(f"El valor no puede ser menor que {min_val}.")
    if max_val is not None and valor > max_val:
        raise ValueError(f"El valor no puede ser mayor que {max_val}.")
    return valor


def leer_numero(mensaje, tipo=float, min_val=None, max_val=None):
    while True:
        try:
            return validar_numero(input(mensaje), tipo, min_val, max_val)
        except ValueError as err:
            print(f"[ERROR] {err}")


def leer_texto_no_vacio(mensaje):
    while True:
        texto = input(mensaje).strip()
        if texto:
            return texto
        print("[ERROR] El campo no puede estar vacío.")


def leer_clave(mensaje):
    try:
        return getpass(mensaje).strip()
    except Exception:
        return input(mensaje).strip()


def autenticar_usuario(max_intentos=3):
    for intento in range(1, max_intentos + 1):
        print("\n=== LOGIN - DIABETCARE ===")
        usuario = input("Usuario: ").strip()
        clave = leer_clave("Contraseña: ")
        hash_ingresado = hashlib.sha256(clave.encode("utf-8")).hexdigest()
        if usuario == USUARIO_DEMO and hash_ingresado == HASH_CLAVE_DEMO:
            print("Acceso concedido.\n")
            return True
        print(f"[ERROR] Credenciales incorrectas. Intentos restantes: {max_intentos - intento}")
    print("[BLOQUEO] Se superó el número máximo de intentos.")
    return False


def calcular_imc(peso_kg, talla_m):
    if peso_kg <= 0 or talla_m <= 0:
        raise ValueError("Peso y talla deben ser mayores que cero.")
    imc = peso_kg / (talla_m ** 2)
    if imc < 18.5:
        categoria = "Bajo peso"
    elif imc < 25.0:
        categoria = "Normopeso"
    elif imc < 30.0:
        categoria = "Sobrepeso"
    else:
        categoria = "Obesidad"
    return round(imc, 2), categoria


def registrar_paciente(nombre=None, edad=None, peso=None, talla=None, db=None):
    if db is None:
        db = pacientes_db
    if nombre is None:
        print("\n--- Registro de Paciente ---")
        nombre = leer_texto_no_vacio("Nombre del paciente: ")
        edad = leer_numero("Edad (años): ", int, *RANGO_VALIDEZ_FISICA["edad"])
        peso = leer_numero("Peso (kg): ", float, *RANGO_VALIDEZ_FISICA["peso"])
        talla = leer_numero("Talla (m, ej. 1.70): ", float, *RANGO_VALIDEZ_FISICA["talla"])
    imc, categoria = calcular_imc(peso, talla)
    ficha = {"nombre": nombre, "edad": edad, "peso_kg": peso, "talla_m": talla,
             "imc": imc, "categoria_imc": categoria}
    db.append(ficha)
    return ficha


def listar_pacientes(db=None):
    if db is None:
        db = pacientes_db
    print("\n--- Pacientes Registrados ---")
    if not db:
        print("No hay pacientes registrados aún.")
        return
    for i, p in enumerate(db, start=1):
        print(f"{i}. {p['nombre']} | Edad: {p['edad']} años | Peso: {p['peso_kg']:.1f} kg | "
              f"Talla: {p['talla_m']:.2f} m | IMC: {p['imc']} ({p['categoria_imc']})")


def cargar_datos_demo():
    registrar_paciente("Paciente Demo 1", 45, 72.0, 1.70)
    registrar_paciente("Paciente Demo 2", 58, 84.5, 1.65)


def validar_lecturas(glucosa, temperatura, presion_sis, hba1c):
    for nombre, valor in (("glucosa", glucosa), ("temperatura", temperatura),
                          ("presion_sis", presion_sis), ("hba1c", hba1c)):
        minimo, maximo = RANGO_VALIDEZ_FISICA[nombre]
        if not (isinstance(valor, (int, float)) and math.isfinite(valor)
                and minimo <= valor <= maximo):
            raise ValueError(f"Lectura inválida de {nombre}: {valor} (rango {minimo}-{maximo}).")


def evaluar_signos_clinicos(glucosa, temperatura, presion_sis, hba1c,
                            paciente="Paciente", regla_estricta=False):
    validar_lecturas(glucosa, temperatura, presion_sis, hba1c)
    alertas, acciones, niveles = [], [], {}

    u_hipo, u_alta, u_severa = UMBRALES_GLUCOSA
    limite_alto = UMBRAL_GLUCOSA_ESTRICTO if regla_estricta else u_alta
    if glucosa < u_hipo:
        niveles["glucosa"] = "HIPOGLUCEMIA"
        alertas.append(f"Glucosa baja ({glucosa:.1f} mg/dL < {u_hipo:.0f} mg/dL).")
        acciones.append("Si está consciente, aplicar regla de 15 g de carbohidratos de acción rápida y reevaluar en 15 min.")
    elif glucosa >= u_severa:
        niveles["glucosa"] = "HIPERGLUCEMIA_SEVERA"
        alertas.append(f"Glucosa marcadamente elevada ({glucosa:.1f} mg/dL >= {u_severa:.0f} mg/dL); riesgo de CAD/SHH.")
        acciones.append("Hidratar con agua, verificar cetonas y buscar atención médica inmediata ante síntomas de alarma.")
    elif glucosa >= limite_alto:
        niveles["glucosa"] = "HIPERGLUCEMIA_MODERADA"
        alertas.append(f"Glucosa elevada ({glucosa:.1f} mg/dL >= {limite_alto:.0f} mg/dL).")
        acciones.append("Registrar contexto (ayuno/postprandial), hidratar y dar seguimiento clínico.")
    else:
        niveles["glucosa"] = "DENTRO_DE_RANGO"

    u_febricula, u_fiebre = UMBRALES_TEMP
    if temperatura >= u_fiebre:
        niveles["temperatura"] = "FIEBRE"
        alertas.append(f"Temperatura febril ({temperatura:.1f} °C >= {u_fiebre:.1f} °C); posible infección.")
        acciones.append("Intensificar monitoreo de glucosa y consultar al médico para evaluar foco infeccioso.")
    elif temperatura >= u_febricula:
        niveles["temperatura"] = "FEBRICULA"
        alertas.append(f"Temperatura ligeramente elevada ({temperatura:.1f} °C).")
        acciones.append("Observar evolución térmica e hidratación.")
    else:
        niveles["temperatura"] = "NORMAL"

    u_meta_dm, u_hta, u_crisis = UMBRALES_PRESION_SIS
    if presion_sis >= u_crisis:
        niveles["presion_sis"] = "CRISIS_HIPERTENSIVA_ALERTA"
        alertas.append(f"Presión sistólica muy elevada ({presion_sis} mmHg >= {u_crisis} mmHg).")
        acciones.append("Solicitar evaluación médica urgente.")
    elif presion_sis >= u_hta:
        niveles["presion_sis"] = "HIPERTENSION_UMBRAL"
        alertas.append(f"Presión sistólica en rango hipertensivo ({presion_sis} mmHg >= {u_hta} mmHg).")
        acciones.append("Repetir medición en reposo y coordinar control médico (OMS/OPS).")
    elif presion_sis >= u_meta_dm:
        niveles["presion_sis"] = "LIMITROFE_EN_DIABETES"
        alertas.append(f"Presión sistólica entre {u_meta_dm} y {u_hta - 1} mmHg (sobre meta <{u_meta_dm} mmHg en diabetes).")
        acciones.append("Revisar hábitos (sodio, actividad física, adherencia) con el equipo de salud.")
    else:
        niveles["presion_sis"] = "NORMAL"

    u_corte, u_meta, u_deficiente = UMBRALES_HBA1C
    if hba1c >= u_deficiente:
        niveles["hba1c"] = "CONTROL_DEFICIENTE"
        alertas.append(f"HbA1c deficiente ({hba1c:.1f}% >= {u_deficiente:.1f}%).")
        acciones.append("Revisión médica pronta del plan terapéutico para reducir riesgo de complicaciones crónicas.")
    elif hba1c >= u_meta:
        niveles["hba1c"] = "CONTROL_LIMITE"
        alertas.append(f"HbA1c por encima del objetivo habitual (>= {u_meta:.1f}%).")
        acciones.append("Optimizar adherencia, alimentación y seguimiento trimestral.")
    elif hba1c >= u_corte:
        niveles["hba1c"] = "ZONA_DIAGNOSTICA_CORTA"
        acciones.append("Contrastar con pruebas de glucosa y criterio médico.")
    else:
        niveles["hba1c"] = "BAJO_CORTE_DIAGNOSTICO"

    return {"paciente": paciente, "glucosa": glucosa, "temperatura": temperatura,
            "presion_sis": presion_sis, "hba1c": hba1c, "regla_estricta": regla_estricta,
            "niveles": niveles, "alertas": alertas, "acciones": acciones,
            "requiere_atencion": len(alertas) > 0}


def imprimir_evaluacion(r):
    print(f"\n--- Evaluación Clínica: {r['paciente']} ---")
    print(f"Lecturas -> Glucosa: {r['glucosa']:.1f} mg/dL | Temp: {r['temperatura']:.1f} °C | "
          f"PA Sistólica: {r['presion_sis']} mmHg | HbA1c: {r['hba1c']:.1f}%")
    print(f"Clasificación por variable: {r['niveles']}")
    if r["alertas"]:
        print("Alertas detectadas:")
        for a in r["alertas"]:
            print(f"  * {a}")
        print("Acciones sugeridas (orientativas, no reemplazan consulta médica):")
        for acc in r["acciones"]:
            print(f"  - {acc}")
    else:
        print("Estado: Sin alertas críticas en los parámetros evaluados.")


def mostrar_historial(db=None):
    if db is None:
        db = historial_lecturas_db
    print("\n--- Historial de Evaluaciones ---")
    if not db:
        print("Aún no hay evaluaciones registradas.")
    for i, r in enumerate(db, start=1):
        print(f"{i}. {r['paciente']} | Glucosa {r['glucosa']:.1f} | "
              f"Alertas: {len(r['alertas'])}")


def gestionar_contactos_emergencia(db=None):
    if db is None:
        db = contactos_emergencia_db
    while True:
        print("\n--- Contactos de Emergencia ---")
        print("1. Registrar contacto\n2. Ver contactos\n3. Volver")
        op = leer_numero("Opción: ", int, 1, 3)
        if op == 1:
            db.append({"nombre": leer_texto_no_vacio("Nombre del contacto: "),
                       "telefono": leer_texto_no_vacio("Teléfono: ")})
            print("Contacto guardado.")
        elif op == 2:
            if not db:
                print("No hay contactos registrados.")
            for i, c in enumerate(db, start=1):
                print(f"{i}. {c['nombre']} -> {c['telefono']}")
        else:
            break
    return db


CATALOGO_BLE = {1: "Glucómetro BLE - Modelo GC-100",
                2: "Tensiómetro Digital BLE - Modelo BP-200",
                3: "Termómetro Clínico IR - Modelo TM-300"}


def gestionar_dispositivos(db=None):
    if db is None:
        db = dispositivos_conectados_db
    while True:
        print("\n--- Dispositivos Conectados (simulado) ---")
        print("1. Vincular dispositivo Bluetooth\n2. Vincular por identificador\n"
              "3. Ver dispositivos vinculados\n4. Volver")
        op = leer_numero("Opción: ", int, 1, 4)
        if op == 1:
            for k, v in CATALOGO_BLE.items():
                print(f"{k}. {v}")
            disp = CATALOGO_BLE[leer_numero("Seleccione dispositivo: ", int, 1, len(CATALOGO_BLE))]
            db.append({"tipo": "Bluetooth", "dispositivo": disp})
            print(f"Vinculado correctamente: {disp}")
        elif op == 2:
            ident = leer_texto_no_vacio("Ingrese ID o número del dispositivo: ")
            db.append({"tipo": "ID", "dispositivo": ident})
            print(f"Dispositivo asociado: {ident}")
        elif op == 3:
            if not db:
                print("Sin dispositivos conectados.")
            for i, d in enumerate(db, start=1):
                print(f"{i}. [{d['tipo']}] {d['dispositivo']}")
        else:
            break
    return db


def calcular_pago_servicio(cantidad_pacientes, es_miembro=False, codigo_miembro=None):
    if cantidad_pacientes <= 0:
        raise ValueError("La cantidad de pacientes debe ser mayor que cero.")
    subtotal = round(cantidad_pacientes * TARIFA_BASE_SOLES, 2)
    if not es_miembro:
        return {"autorizado": True, "subtotal": subtotal, "total": subtotal, "descuento_aplicado": "0%"}
    if codigo_miembro != CODIGO_MIEMBRO_DEMO:
        return {"autorizado": False, "subtotal": subtotal, "total": subtotal,
                "motivo": "Código de miembro inválido"}
    total = round(subtotal * (1 - DESCUENTO_MIEMBRO), 2)
    return {"autorizado": True, "subtotal": subtotal, "total": total, "descuento_aplicado": "20%"}


def responder_asistente_orientativo(estado_animo, calificacion):
    animo = estado_animo.strip().lower()
    if animo in ("bien", "bueno", "motivado"):
        msg_animo = "Excelente disposición. Mantener rutinas estables favorece el seguimiento diario."
    elif animo in ("mal", "cansado", "preocupado"):
        msg_animo = ("Lamento que atravieses un momento difícil. Este módulo es solo orientativo "
                     "y no sustituye apoyo médico ni psicológico.")
    else:
        msg_animo = "Respuesta registrada. Recuerda anotar síntomas o mediciones relevantes para tu consulta."

    if 1 <= calificacion < 5:
        msg_cal = "Gracias por tu retroalimentación; se buscará mejorar la claridad de las indicaciones."
    elif calificacion == 5:
        msg_cal = "Calificación intermedia registrada."
    elif 5 < calificacion <= 10:
        msg_cal = "Gracias por tu valoración positiva."
    else:
        msg_cal = "Calificación fuera del rango 1-10."
    return f"{msg_animo} {msg_cal}"


def generar_serie_simulada(n=24, semilla=42):
    rng = np.random.default_rng(semilla)
    serie = rng.normal(loc=130, scale=45, size=n)
    return np.clip(serie, *RANGO_VALIDEZ_FISICA["glucosa"]).round(1)


def analizar_y_graficar_serie(lecturas_glucosa, guardar_png=True, mostrar=True):
    arr = np.asarray(lecturas_glucosa, dtype=float)
    if arr.size == 0:
        raise ValueError("La serie de glucosa está vacía.")
    u_hipo, u_alta, u_severa = UMBRALES_GLUCOSA
    mask_hipo = arr < u_hipo
    mask_sev = arr >= u_severa

    resumen = {
        "n_muestras": int(arr.size),
        "media": round(float(np.mean(arr)), 2),
        "mediana": round(float(np.median(arr)), 2),
        "desviacion_estandar": round(float(np.std(arr)), 2),
        "minimo": float(np.min(arr)),
        "maximo": float(np.max(arr)),
        "episodios_hipoglucemia": int(np.sum(mask_hipo)),
        "episodios_hiperglucemia_severa": int(np.sum(mask_sev)),
    }

    tomas = np.arange(1, arr.size + 1)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(tomas, arr, marker="o", linewidth=2, label="Glucosa registrada (mg/dL)")
    ax.scatter(tomas[mask_hipo], arr[mask_hipo], color="red", zorder=5, s=70, label="Hipoglucemia")
    ax.scatter(tomas[mask_sev], arr[mask_sev], color="darkorange", zorder=5, s=70, label="Hiperglucemia severa")
    ax.axhline(u_hipo, linestyle="--", linewidth=1.2, color="red", label=f"Hipoglucemia ({u_hipo:.0f} mg/dL)")
    ax.axhline(u_alta, linestyle=":", linewidth=1.2, color="gray", label=f"Referencia alta ({u_alta:.0f} mg/dL)")
    ax.axhline(u_severa, linestyle="-.", linewidth=1.2, color="darkorange", label=f"Alerta severa ({u_severa:.0f} mg/dL)")
    ax.set_title("Evolución de glucosa en sangre y umbrales de referencia")
    ax.set_xlabel("Número de medición")
    ax.set_ylabel("Concentración de glucosa (mg/dL)")
    ax.legend(loc="best", fontsize=8)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    if guardar_png:
        fig.savefig(ARCHIVO_GRAFICO_SERIE, dpi=150)
    if mostrar:
        plt.show()
    plt.close(fig)
    return resumen


def generar_paciente_simulado(rng):
    r = RANGO_VALIDEZ_FISICA
    return {
        "glucosa": float(np.clip(rng.normal(125, 45), *r["glucosa"])),
        "temperatura": float(np.clip(rng.normal(36.8, 0.5), *r["temperatura"])),
        "presion_sis": int(np.clip(rng.normal(125, 15), *r["presion_sis"])),
        "hba1c": float(np.clip(rng.normal(6.4, 1.0), *r["hba1c"])),
    }


def experimento_reglas(n_pacientes=500, repeticiones=20, semilla=42, guardar=True, mostrar=True):
    rng = np.random.default_rng(semilla)
    filas = []
    for rep in range(1, repeticiones + 1):
        total = {False: 0, True: 0}
        con_alerta = {False: 0, True: 0}
        for _ in range(n_pacientes):
            datos = generar_paciente_simulado(rng)
            for estricta in (False, True):
                res = evaluar_signos_clinicos(**datos, regla_estricta=estricta)
                total[estricta] += len(res["alertas"])
                con_alerta[estricta] += int(res["requiere_atencion"])
        filas.append({
            "repeticion": rep, "n_pacientes": n_pacientes,
            "alertas_estandar": total[False], "alertas_estricta": total[True],
            "pct_con_alerta_estandar": round(100 * con_alerta[False] / n_pacientes, 2),
            "pct_con_alerta_estricta": round(100 * con_alerta[True] / n_pacientes, 2),
        })

    est = np.array([f["pct_con_alerta_estandar"] for f in filas])
    estr = np.array([f["pct_con_alerta_estricta"] for f in filas])
    resumen = {
        "pct_alerta_estandar_media": round(float(est.mean()), 2),
        "pct_alerta_estandar_desv": round(float(est.std()), 2),
        "pct_alerta_estricta_media": round(float(estr.mean()), 2),
        "pct_alerta_estricta_desv": round(float(estr.std()), 2),
        "aumento_puntos_porcentuales": round(float((estr - est).mean()), 2),
    }

    if guardar:
        with open(ARCHIVO_EXPERIMENTO, "w", newline="", encoding="utf-8") as f:
            escritor = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
            escritor.writeheader()
            escritor.writerows(filas)

    fig, ax = plt.subplots(figsize=(5.5, 4))
    medias = [resumen["pct_alerta_estandar_media"], resumen["pct_alerta_estricta_media"]]
    desvs = [resumen["pct_alerta_estandar_desv"], resumen["pct_alerta_estricta_desv"]]
    ax.bar(["Regla estándar\n(>=180 mg/dL)", "Regla estricta\n(>=140 mg/dL)"], medias,
           yerr=desvs, capsize=6, color=["steelblue", "indianred"])
    ax.set_ylabel("Pacientes con al menos 1 alerta (%)")
    ax.set_title(f"Comparación de reglas ({repeticiones} repeticiones x {n_pacientes} pacientes)")
    ax.grid(True, axis="y", alpha=0.3)
    fig.tight_layout()
    if guardar:
        fig.savefig(ARCHIVO_GRAFICO_EXPERIMENTO, dpi=150)
    if mostrar:
        plt.show()
    plt.close(fig)
    return resumen


def _intentar(funcion):
    try:
        return funcion()
    except ValueError:
        return "ValueError"


def _resumen_niveles(res, *variables):
    return " | ".join(f"{v}={res['niveles'][v]}" for v in variables)


def _alertas_comparacion():
    a = evaluar_signos_clinicos(150.0, 36.7, 134, 6.8, regla_estricta=False)
    b = evaluar_signos_clinicos(150.0, 36.7, 134, 6.8, regla_estricta=True)
    return f"estandar={len(a['alertas'])}, estricta={len(b['alertas'])}"


def _acciones_distintas():
    h = evaluar_signos_clinicos(58.0, 36.5, 115, 6.2)
    g = evaluar_signos_clinicos(275.0, 38.3, 152, 8.6)
    return "acciones distintas" if h["acciones"] != g["acciones"] else "acciones iguales"


def construir_casos_prueba():
    return [
        ("Normal", "G=105, T=36.6, PA=118, HbA1c=5.8", "sin alertas",
         lambda: "sin alertas" if not evaluar_signos_clinicos(105.0, 36.6, 118, 5.8)["requiere_atencion"] else "con alertas"),
        ("Límite", "G=70, T=38.0, PA=140, HbA1c=7.0",
         "glucosa=DENTRO_DE_RANGO | temperatura=FIEBRE | presion_sis=HIPERTENSION_UMBRAL | hba1c=CONTROL_LIMITE",
         lambda: _resumen_niveles(evaluar_signos_clinicos(70.0, 38.0, 140, 7.0),
                                  "glucosa", "temperatura", "presion_sis", "hba1c")),
        ("Hipoglucemia", "G=58", "glucosa=HIPOGLUCEMIA",
         lambda: _resumen_niveles(evaluar_signos_clinicos(58.0, 36.5, 115, 6.2), "glucosa")),
        ("Hiperglucemia severa", "G=275, T=38.3, PA=152, HbA1c=8.6", "glucosa=HIPERGLUCEMIA_SEVERA",
         lambda: _resumen_niveles(evaluar_signos_clinicos(275.0, 38.3, 152, 8.6), "glucosa")),
        ("Decisión distinta", "G=58 vs G=275", "acciones distintas", _acciones_distintas),
        ("Entrada inválida (texto)", "'abc' como edad", "ValueError",
         lambda: _intentar(lambda: validar_numero("abc", int, 0, 120))),
        ("Entrada inválida (nan)", "'nan' como peso", "ValueError",
         lambda: _intentar(lambda: validar_numero("nan", float, 2.0, 300.0))),
        ("Fuera de rango", "-5 como peso", "ValueError",
         lambda: _intentar(lambda: validar_numero("-5", float, 2.0, 300.0))),
        ("Coma decimal", "'70,5' como glucosa", "70.5",
         lambda: str(validar_numero("70,5", float, 20.0, 700.0))),
        ("Sensor devuelve cero", "G=0", "ValueError",
         lambda: _intentar(lambda: evaluar_signos_clinicos(0, 36.6, 118, 5.8))),
        ("IMC", "72 kg, 1.70 m", "(24.91, 'Normopeso')", lambda: str(calcular_imc(72.0, 1.70))),
        ("Pago inválido", "0 pacientes", "ValueError",
         lambda: _intentar(lambda: calcular_pago_servicio(0))),
        ("Miembro código malo", "2 pacientes, código 999", "autorizado=False",
         lambda: f"autorizado={calcular_pago_servicio(2, True, 999)['autorizado']}"),
        ("Miembro código válido", "2 pacientes, código 123", "total=320.8",
         lambda: f"total={calcular_pago_servicio(2, True, 123)['total']}"),
        ("Comparación de reglas", "G=150, T=36.7, PA=134, HbA1c=6.8",
         "estandar=1, estricta=2", _alertas_comparacion),
    ]


def ejecutar_pruebas_sistema(guardar_csv=True):
    print("\n" + "=" * 72)
    print("MATRIZ DE PRUEBAS - DIABETCARE")
    print("=" * 72)
    filas = []
    for i, (escenario, entrada, esperado, funcion) in enumerate(construir_casos_prueba(), start=1):
        obtenido = funcion()
        correcto = "Sí" if obtenido == esperado else "NO"
        filas.append({"n": i, "escenario": escenario, "entrada": entrada,
                      "esperado": esperado, "obtenido": obtenido, "correcto": correcto})
        print(f"[{correcto:>2}] {i:>2}. {escenario:<26} esperado: {esperado}\n"
              f"{'':>9}obtenido: {obtenido}")

    aprobadas = sum(f["correcto"] == "Sí" for f in filas)
    print(f"\nResultado: {aprobadas}/{len(filas)} pruebas correctas.")
    if guardar_csv:
        with open(ARCHIVO_PRUEBAS, "w", newline="", encoding="utf-8") as f:
            escritor = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
            escritor.writeheader()
            escritor.writerows(filas)
        print(f"Evidencia guardada en {ARCHIVO_PRUEBAS}")
    return filas


def opcion_evaluar_paciente():
    nombre = leer_texto_no_vacio("Nombre del paciente a evaluar: ")
    glu = leer_numero("Glucosa (mg/dL): ", float, *RANGO_VALIDEZ_FISICA["glucosa"])
    tmp = leer_numero("Temperatura (°C): ", float, *RANGO_VALIDEZ_FISICA["temperatura"])
    pa = leer_numero("Presión arterial sistólica (mmHg): ", int, *RANGO_VALIDEZ_FISICA["presion_sis"])
    hba = leer_numero("Hemoglobina HbA1c (%): ", float, *RANGO_VALIDEZ_FISICA["hba1c"])
    estricta = input("¿Aplicar regla estricta? (s/n): ").strip().lower() == "s"
    res = evaluar_signos_clinicos(glu, tmp, pa, hba, paciente=nombre, regla_estricta=estricta)
    historial_lecturas_db.append(res)
    imprimir_evaluacion(res)


def opcion_pago():
    cant = leer_numero("Cantidad de pacientes a tratar: ", int, 1, 500)
    es_m = input("¿Es miembro? (s/n): ").strip().lower() == "s"
    cod = leer_numero("Código de miembro: ", int) if es_m else None
    print("Resultado de pago:", calcular_pago_servicio(cant, es_miembro=es_m, codigo_miembro=cod))


def opcion_serie():
    glucosas = [r["glucosa"] for r in historial_lecturas_db]
    if len(glucosas) >= 2:
        print(f"Usando {len(glucosas)} lecturas del historial.")
    else:
        print("Historial insuficiente (<2 lecturas): se usa una serie simulada reproducible.")
        glucosas = generar_serie_simulada()
    print("Estadísticas:", analizar_y_graficar_serie(glucosas))


def cargar_lecturas_csv(ruta):
    lecturas = []
    with open(ruta, newline="", encoding="utf-8") as f:
        for fila in csv.DictReader(f):
            lecturas.append(validar_numero(fila["glucosa"], float, *RANGO_VALIDEZ_FISICA["glucosa"]))
    if not lecturas:
        raise ValueError("El archivo no contiene lecturas.")
    return lecturas


def parsear_valores(texto):
    lecturas = [validar_numero(t, float, *RANGO_VALIDEZ_FISICA["glucosa"])
                for t in texto.split(",") if t.strip()]
    if not lecturas:
        raise ValueError("No se ingresaron valores.")
    return lecturas


def opcion_serie_propia():
    entrada = leer_texto_no_vacio("Ruta de un .csv (columna 'glucosa') o valores separados por coma: ")
    try:
        if entrada.lower().endswith(".csv"):
            lecturas = cargar_lecturas_csv(entrada)
        else:
            lecturas = parsear_valores(entrada)
        print("Estadísticas:", analizar_y_graficar_serie(lecturas))
    except (OSError, KeyError, ValueError) as err:
        print(f"[ERROR] {err}")


def opcion_asistente():
    animo = leer_texto_no_vacio("¿Cómo te sientes hoy? (bien/mal/otro): ")
    cal = leer_numero("Califica la aplicación (1-10): ", int, 1, 10)
    print(responder_asistente_orientativo(animo, cal))


def menu_interactivo():
    acciones = {
        1: lambda: print(f"Registrado: {registrar_paciente()['nombre']}"),
        2: listar_pacientes,
        3: opcion_evaluar_paciente,
        4: mostrar_historial,
        5: gestionar_contactos_emergencia,
        6: gestionar_dispositivos,
        7: opcion_pago,
        8: opcion_serie,
        9: opcion_asistente,
        10: lambda: print("Experimento:", experimento_reglas()),
        11: ejecutar_pruebas_sistema,
        12: opcion_serie_propia,
    }
    while True:
        print("\n================ DIABETCARE (MENÚ PRINCIPAL) ================")
        print("1. Registrar paciente          7. Cálculo de pago / membresía")
        print("2. Ver pacientes               8. Analizar serie de glucosa + gráfico")
        print("3. Evaluar signos clínicos     9. Asistente orientativo")
        print("4. Ver historial de evaluaciones 10. Experimento regla estándar vs estricta")
        print("5. Contactos de emergencia     11. Ejecutar matriz de pruebas")
        print("6. Dispositivos conectados     12. Analizar serie propia (CSV o valores)")
        print("13. Salir")
        op = leer_numero("Seleccione una opción (1-13): ", int, 1, 13)
        if op == 13:
            print("Finalizando sesión en DiabetCare.")
            break
        try:
            acciones[op]()
        except ValueError as err:
            print(f"[ERROR] {err}")


def ejecutar_demo():
    inicio = time.perf_counter()
    cargar_datos_demo()
    listar_pacientes()
    ejecutar_pruebas_sistema()

    serie = [98, 145, 65, 186, 255, 124, 110, 138]
    print("\nResumen estadístico de la serie:", analizar_y_graficar_serie(serie))

    print("\nExperimento regla estándar vs. estricta (semilla 42)...")
    print("Resumen:", experimento_reglas())
    print(f"\nTiempo total de la demo: {time.perf_counter() - inicio:.2f} s")


def main(modo=MODO_EJECUCION):
    try:
        if modo == "menu":
            if autenticar_usuario():
                cargar_datos_demo()
                menu_interactivo()
        else:
            ejecutar_demo()
    except (KeyboardInterrupt, EOFError):
        print("\nEjecución interrumpida por el usuario.")


if __name__ == "__main__":
    main()
