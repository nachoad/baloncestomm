"""Web para convocar jugadores de baloncesto de forma justa."""

import hmac
import os
from datetime import date
from functools import wraps

from flask import Flask, abort, flash, redirect, render_template, request, session, url_for

from almacen import AlmacenDisco, Datos, ErrorDatos, Jugador, Partido, validar_fecha, validar_nombre
from github import AlmacenGitHub, ErrorGitHub
from seleccion import historiales, proponer

CARPETA = os.path.dirname(os.path.abspath(__file__))


def crear_almacen():
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        return AlmacenGitHub(
            repo=os.environ.get("GITHUB_REPO", "nachoad/baloncestomm"),
            rama=os.environ.get("GITHUB_RAMA", "main"),
            carpeta=os.environ.get("GITHUB_RUTA", "datos"),
            token=token,
        )
    return AlmacenDisco(os.environ.get("DATOS_DIR", os.path.join(CARPETA, "datos")))


def crear_app(almacen=None, clave: str | None = None) -> Flask:
    app = Flask(__name__)
    app.secret_key = os.environ.get("SECRET_KEY") or os.urandom(32)
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    if os.environ.get("RENDER"):
        app.config["SESSION_COOKIE_SECURE"] = True
    clave = clave if clave is not None else os.environ.get("ENTRENADOR_CLAVE", "")
    datos = Datos(almacen or crear_almacen())

    # --- acceso ----------------------------------------------------------

    def requiere_entrenador(vista):
        @wraps(vista)
        def envoltura(*args, **kwargs):
            if clave and not session.get("entrenador"):
                return redirect(url_for("entrar", siguiente=request.path))
            return vista(*args, **kwargs)
        return envoltura

    @app.route("/entrar", methods=["GET", "POST"])
    def entrar():
        if not clave:
            return redirect(url_for("inicio"))
        if request.method == "POST":
            if hmac.compare_digest(request.form.get("clave", "").encode(), clave.encode()):
                session["entrenador"] = True
                session.permanent = True
                siguiente = request.args.get("siguiente", "/")
                return redirect(siguiente if siguiente.startswith("/") and not siguiente.startswith("//") else "/")
            flash("Clave incorrecta.", "error")
        return render_template("entrar.html")

    @app.route("/salir", methods=["POST"])
    def salir():
        session.clear()
        return redirect(url_for("entrar"))

    @app.context_processor
    def globales():
        return {"con_clave": bool(clave)}

    # --- errores ---------------------------------------------------------

    @app.errorhandler(ErrorDatos)
    def error_datos(e):
        return render_template("error.html", mensaje=str(e)), 500

    @app.errorhandler(ErrorGitHub)
    def error_github(e):
        return render_template("error.html", mensaje=str(e)), 502

    def buscar_partido(partidos: list[Partido], fecha: str) -> Partido:
        for p in partidos:
            if p.fecha == fecha:
                return p
        abort(404)

    # --- partidos --------------------------------------------------------

    @app.route("/")
    @requiere_entrenador
    def inicio():
        jugadores, partidos = datos.cargar()
        abiertos = [p for p in partidos if not p.cerrado]
        ultimos = [p for p in partidos if p.cerrado][-3:][::-1]
        return render_template(
            "inicio.html", abiertos=abiertos, ultimos=ultimos, hay_jugadores=bool(jugadores),
            hoy=date.today().isoformat(),
        )

    @app.route("/partidos", methods=["POST"])
    @requiere_entrenador
    def crear_partido():
        _, partidos = datos.cargar()
        try:
            fecha = validar_fecha(request.form.get("fecha", ""))
            plazas = int(request.form.get("plazas", "0"))
            if plazas < 1:
                raise ValueError("Las plazas deben ser al menos 1.")
        except ValueError as e:
            flash(str(e), "error")
            return redirect(url_for("inicio"))
        if any(p.fecha == fecha for p in partidos):
            flash("Ya hay un partido en esa fecha.", "error")
            return redirect(url_for("partido", fecha=fecha))
        rival = " ".join(request.form.get("rival", "").replace("=", "").split())
        partidos.append(Partido(fecha=fecha, rival=rival, plazas=plazas))
        datos.guardar_partidos(partidos, f"Nuevo partido {fecha}")
        return redirect(url_for("partido", fecha=fecha))

    @app.route("/partido/<fecha>")
    @requiere_entrenador
    def partido(fecha):
        jugadores, partidos = datos.cargar()
        p = buscar_partido(partidos, fecha)
        visibles = [j for j in jugadores if j.activo or j.nombre in p.apuntados]
        candidatos = proponer(p, partidos) if not p.cerrado else []
        hist = historiales(partidos, antes_de=p.fecha)
        return render_template("partido.html", p=p, jugadores=visibles, candidatos=candidatos, hist=hist)

    @app.route("/partido/<fecha>/apuntados", methods=["POST"])
    @requiere_entrenador
    def guardar_apuntados(fecha):
        jugadores, partidos = datos.cargar()
        p = buscar_partido(partidos, fecha)
        if p.cerrado:
            flash("El partido está cerrado. Reábrelo para cambiarlo.", "error")
            return redirect(url_for("partido", fecha=fecha))
        nombres = {j.nombre for j in jugadores}
        elegidos = request.form.getlist("apuntado")
        p.apuntados = [j.nombre for j in jugadores if j.nombre in elegidos and j.nombre in nombres]
        try:
            plazas = int(request.form.get("plazas", p.plazas))
            if plazas >= 1:
                p.plazas = plazas
        except ValueError:
            pass
        datos.guardar_partidos(partidos, f"Apuntados {fecha}")
        flash("Apuntados guardados. Abajo tienes la propuesta de convocatoria.", "ok")
        return redirect(url_for("partido", fecha=fecha) + "#propuesta")

    @app.route("/partido/<fecha>/confirmar", methods=["POST"])
    @requiere_entrenador
    def confirmar(fecha):
        _, partidos = datos.cargar()
        p = buscar_partido(partidos, fecha)
        if p.cerrado:
            return redirect(url_for("partido", fecha=fecha))
        elegidos = request.form.getlist("convocado")
        p.convocados = [n for n in p.apuntados if n in elegidos]
        if not p.convocados:
            flash("Marca al menos un jugador convocado.", "error")
            return redirect(url_for("partido", fecha=fecha) + "#propuesta")
        p.cerrado = True
        datos.guardar_partidos(partidos, f"Convocatoria {fecha}")
        if len(p.convocados) != p.plazas:
            flash(f"Convocatoria guardada con {len(p.convocados)} jugadores para {p.plazas} plazas.", "aviso")
        else:
            flash("Convocatoria guardada.", "ok")
        return redirect(url_for("partido", fecha=fecha))

    @app.route("/partido/<fecha>/reabrir", methods=["POST"])
    @requiere_entrenador
    def reabrir(fecha):
        _, partidos = datos.cargar()
        p = buscar_partido(partidos, fecha)
        p.cerrado = False
        p.convocados = []
        datos.guardar_partidos(partidos, f"Reabierto {fecha}")
        flash("Partido reabierto: la convocatoria anterior se ha borrado.", "aviso")
        return redirect(url_for("partido", fecha=fecha))

    @app.route("/partido/<fecha>/borrar", methods=["POST"])
    @requiere_entrenador
    def borrar(fecha):
        _, partidos = datos.cargar()
        p = buscar_partido(partidos, fecha)
        partidos.remove(p)
        datos.guardar_partidos(partidos, f"Borrado partido {fecha}")
        flash(f"Partido del {p.fecha_legible} borrado.", "ok")
        return redirect(url_for("inicio"))

    # --- histórico -------------------------------------------------------

    @app.route("/historico")
    @requiere_entrenador
    def historico():
        jugadores, partidos = datos.cargar()
        cerrados = [p for p in partidos if p.cerrado][::-1]
        hist = historiales(partidos)
        resumen = []
        for j in jugadores:
            h = hist.get(j.nombre)
            if h is None and not j.activo:
                continue
            resumen.append((j, h))
        # Primero quien más veces se ha quedado fuera; si empatan, quien menos ha ido.
        resumen.sort(key=lambda r: (
            -(r[1].fuera if r[1] else 0),
            r[1].convocatorias if r[1] else 0,
            r[0].nombre.lower(),
        ))
        return render_template("historico.html", partidos=cerrados, resumen=resumen)

    # --- jugadores -------------------------------------------------------

    @app.route("/jugadores")
    @requiere_entrenador
    def jugadores():
        lista, _ = datos.cargar()
        return render_template("jugadores.html", jugadores=lista)

    @app.route("/jugadores/alta", methods=["POST"])
    @requiere_entrenador
    def alta_jugadores():
        lista, _ = datos.cargar()
        existentes = {j.nombre.lower() for j in lista}
        nuevos = []
        for linea in request.form.get("nombres", "").splitlines():
            if not linea.strip():
                continue
            try:
                nombre = validar_nombre(linea)
            except ValueError as e:
                flash(str(e), "error")
                return redirect(url_for("jugadores"))
            if nombre.lower() in existentes:
                flash(f"«{nombre}» ya estaba en la lista.", "aviso")
                continue
            existentes.add(nombre.lower())
            nuevos.append(Jugador(nombre))
        if nuevos:
            lista.extend(nuevos)
            datos.guardar_jugadores(lista, "Alta de jugadores")
            flash(f"Añadidos: {', '.join(j.nombre for j in nuevos)}.", "ok")
        return redirect(url_for("jugadores"))

    @app.route("/jugadores/cambiar", methods=["POST"])
    @requiere_entrenador
    def cambiar_jugador():
        lista, partidos = datos.cargar()
        antiguo = request.form.get("nombre", "")
        j = next((j for j in lista if j.nombre == antiguo), None)
        if j is None:
            abort(404)
        accion = request.form.get("accion")
        if accion == "baja":
            j.activo = False
            datos.guardar_jugadores(lista, f"Baja de {j.nombre}")
        elif accion == "alta":
            j.activo = True
            datos.guardar_jugadores(lista, f"Vuelve {j.nombre}")
        elif accion == "renombrar":
            try:
                nuevo = validar_nombre(request.form.get("nuevo", ""))
            except ValueError as e:
                flash(str(e), "error")
                return redirect(url_for("jugadores"))
            if nuevo == antiguo:
                return redirect(url_for("jugadores"))
            if any(o.nombre.lower() == nuevo.lower() for o in lista if o is not j):
                flash(f"Ya hay un jugador llamado «{nuevo}».", "error")
                return redirect(url_for("jugadores"))
            j.nombre = nuevo
            cambia = False
            for p in partidos:
                for listado in (p.apuntados, p.convocados):
                    for i, n in enumerate(listado):
                        if n == antiguo:
                            listado[i] = nuevo
                            cambia = True
            if cambia:
                datos.guardar_partidos(partidos, f"Renombrado {antiguo} a {nuevo}")
            datos.guardar_jugadores(lista, f"Renombrado {antiguo} a {nuevo}")
            flash(f"«{antiguo}» ahora se llama «{nuevo}».", "ok")
        return redirect(url_for("jugadores"))

    @app.route("/salud")
    def salud():
        return "ok"

    return app


if __name__ == "__main__":
    puerto = int(os.environ.get("PUERTO", "5055"))
    crear_app().run(host="127.0.0.1", port=puerto, debug=os.environ.get("FLASK_DEBUG") == "1")
