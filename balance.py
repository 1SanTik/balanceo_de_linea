from flask import Flask, render_template, request, jsonify

app = Flask(__name__)

def calcular_rpw(tareas, tiempos, precedencias):
    """
    RPW(i) = tiempo(i) + suma de tiempos de todos los sucesores transitivos únicos de i.
    """
    sucesores = {t: [] for t in tareas}
    for tarea, preds in precedencias.items():
        for p in preds:
            if p in sucesores:
                sucesores[p].append(tarea)

    def sucesores_transitivos(tarea):
        visitados = set()
        pila = list(sucesores[tarea])
        while pila:
            actual = pila.pop()
            if actual not in visitados:
                visitados.add(actual)
                pila.extend(sucesores[actual])
        return visitados

    rpw = {}
    for t in tareas:
        suc_set = sucesores_transitivos(t)
        rpw[t] = tiempos[t] + sum(tiempos[s] for s in suc_set)

    return rpw


def balancear_linea(tareas, tiempos, precedencias, tc):
    rpw = calcular_rpw(tareas, tiempos, precedencias)

    # Ordenar por RPW descendente
    tareas_ordenadas = sorted(tareas, key=lambda t: rpw[t], reverse=True)

    estaciones = []
    asignadas_global = set()  # todas las tareas ya asignadas (estaciones previas + actual)

    while len(asignadas_global) < len(tareas):
        estacion_actual = []
        asignadas_estacion = set()  # asignadas en esta estación
        tiempo_acumulado = 0

        for tarea in tareas_ordenadas:
            if tarea in asignadas_global:
                continue

            # Verificar que todos los predecesores estén asignados
            # (en estaciones anteriores O en la misma estación, antes en el orden RPW)
            preds = precedencias.get(tarea, [])
            disponible = all(
                p in asignadas_global or p in asignadas_estacion
                for p in preds
            )

            if not disponible:
                continue

            if tiempo_acumulado + tiempos[tarea] <= tc:
                estacion_actual.append(tarea)
                asignadas_estacion.add(tarea)
                tiempo_acumulado += tiempos[tarea]

        if not estacion_actual:
            # Fallback: asignar la primera tarea elegible (aunque exceda TC)
            for tarea in tareas_ordenadas:
                if tarea in asignadas_global:
                    continue
                preds = precedencias.get(tarea, [])
                if all(p in asignadas_global for p in preds):
                    estacion_actual.append(tarea)
                    tiempo_acumulado += tiempos[tarea]
                    break

        for t in estacion_actual:
            asignadas_global.add(t)

        tiempo_ocioso = tc - tiempo_acumulado
        estaciones.append({
            "numero": len(estaciones) + 1,
            "tareas": estacion_actual,
            "tiempo_asignado": tiempo_acumulado,
            "tiempo_ocioso": tiempo_ocioso
        })

    total_ocioso = sum(e["tiempo_ocioso"] for e in estaciones)
    eficiencia = (sum(tiempos.values()) / (len(estaciones) * tc)) * 100 if estaciones else 0

    return {
        "rpw": rpw,
        "tareas_ordenadas": tareas_ordenadas,
        "estaciones": estaciones,
        "total_ocioso": total_ocioso,
        "eficiencia": round(eficiencia, 2),
        "num_estaciones": len(estaciones)
    }


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/calcular", methods=["POST"])
def calcular():
    data = request.get_json()
    tc = float(data["tc"])
    tareas_data = data["tareas"]

    tareas = [t["id"] for t in tareas_data]
    tiempos = {t["id"]: float(t["tiempo"]) for t in tareas_data}
    precedencias = {}
    for t in tareas_data:
        preds = [p.strip() for p in t["precedencias"] if p.strip() not in ("", "-")]
        precedencias[t["id"]] = preds

    for tarea, preds in precedencias.items():
        for p in preds:
            if p not in tareas:
                return jsonify({"error": f"La tarea '{p}' referenciada en '{tarea}' no existe."}), 400

    for tarea, tiempo in tiempos.items():
        if tiempo > tc:
            return jsonify({"error": f"Tarea '{tarea}' tiene tiempo {tiempo}h > TC={tc}h. Imposible balancear."}), 400

    resultado = balancear_linea(tareas, tiempos, precedencias, tc)
    return jsonify(resultado)


if __name__ == "__main__":
    app.run(debug=True, port=5000)