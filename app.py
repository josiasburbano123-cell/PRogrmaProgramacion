import os

from flask import Flask, redirect, render_template, request, url_for

app = Flask(__name__)

# Los datos se guardan en memoria (no se usan archivos del computador).
estudiantes = []


def evaluar(asistencia, medio, fin, recuperacion=None):
    """Aplica el mismo algoritmo del cuaderno.

    Devuelve (estado, detalle, promedio). Si el estudiante necesita
    recuperación y aún no se ingresó la nota, devuelve (None, None, promedio).
    """
    if asistencia < 75:
        return "Reprobado", "Reprueba por faltas", None

    promedio = (medio + fin) / 2

    if promedio < 4:
        return "Reprobado", "Reprueba por notas", promedio

    if promedio >= 7:
        return "Aprobado", "Aprueba con las notas de medio ciclo y fin de ciclo", promedio

    # 4 <= promedio < 7: prueba de recuperación
    if recuperacion is None:
        return None, None, promedio

    promedio_rec = (promedio + recuperacion) / 2
    if promedio_rec >= 7:
        return "Aprobado", "Aprueba con el examen de recuperación", promedio
    return "Reprobado", "Reprueba por notas con examen de recuperación", promedio


def leer_numero(campo, minimo, maximo, etiqueta):
    texto = request.form.get(campo, "").strip().replace(",", ".")
    if texto == "":
        return None
    try:
        valor = float(texto)
    except ValueError:
        raise ValueError(f"{etiqueta} debe ser un número.")
    if not (minimo <= valor <= maximo):
        raise ValueError(f"{etiqueta} debe estar entre {minimo:g} y {maximo:g}.")
    return valor


def totales():
    aprobados = sum(1 for e in estudiantes if e["estado"] == "Aprobado")
    return {
        "total": len(estudiantes),
        "aprobados": aprobados,
        "reprobados": len(estudiantes) - aprobados,
    }


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html", estudiantes=estudiantes, totales=totales(),
                           error=None, aviso=None, form={}, pedir_recuperacion=False)


@app.route("/agregar", methods=["POST"])
def agregar():
    form = request.form.to_dict()
    nombre = form.get("nombre", "").strip()

    def respuesta(error=None, aviso=None, pedir=False):
        return render_template("index.html", estudiantes=estudiantes, totales=totales(),
                               error=error, aviso=aviso, form=form,
                               pedir_recuperacion=pedir)

    if not nombre:
        return respuesta(error="Ingrese el nombre y apellido del estudiante.")

    try:
        medio = leer_numero("medio", 0, 10, "La nota de medio ciclo")
        fin = leer_numero("fin", 0, 10, "La nota de fin de ciclo")
        asistencia = leer_numero("asistencia", 0, 100, "El puntaje de asistencia")
        recuperacion = leer_numero("recuperacion", 0, 10, "La nota de recuperación")
    except ValueError as e:
        return respuesta(error=str(e))

    if medio is None or fin is None or asistencia is None:
        return respuesta(error="Complete todas las notas y la asistencia.")

    estado, detalle, promedio = evaluar(asistencia, medio, fin, recuperacion)

    if estado is None:
        return respuesta(
            aviso="El estudiante debe dar la prueba de recuperación. "
                  "Ingrese la nota de recuperación y vuelva a agregar.",
            pedir=True,
        )

    estudiantes.append({
        "nombre": nombre,
        "medio": medio,
        "fin": fin,
        "asistencia": asistencia,
        "promedio": promedio,
        "recuperacion": recuperacion if (promedio is not None and 4 <= promedio < 7 and asistencia >= 75) else None,
        "estado": estado,
        "detalle": detalle,
    })
    return redirect(url_for("index"))


@app.route("/reiniciar", methods=["POST"])
def reiniciar():
    estudiantes.clear()
    return redirect(url_for("index"))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
