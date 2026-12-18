from flask import Flask, request, redirect, url_for, flash, render_template_string
import os
from dotenv import load_dotenv
import mysql.connector
from mysql.connector import Error
from datetime import date

load_dotenv()

app = Flask(__name__)
app.secret_key = "sistema_nutricional_2026"


# CONEXION CON MYSQL
def conectar():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "sistema_nutricional"),
        port=int(os.getenv("DB_PORT", "3306")),
        ssl_ca=os.path.join(os.path.dirname(__file__), "isrgrootx1.pem"),
        ssl_verify_cert=True,
    )


# CALCULAR IMC
def calcular_imc(peso, estatura, edad):
    peso = float(peso)
    estatura = float(estatura)

    if peso <= 0 or estatura <= 0:
        return 0, "Datos no válidos"

    imc = peso / (estatura ** 2)

    if int(edad) < 18:
        clasificacion = "Requiere evaluación según edad y sexo"
    elif imc < 18.5:
        clasificacion = "Bajo peso"
    elif imc < 25:
        clasificacion = "Peso normal"
    elif imc < 30:
        clasificacion = "Sobrepeso"
    else:
        clasificacion = "Obesidad"

    return round(imc, 2), clasificacion


# INTERFAZ GENERAL
PLANTILLA = """
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Sistema de Seguimiento Nutricional</title>
    <style>
        * { box-sizing: border-box; }
        body {
            margin: 0;
            font-family: Arial, sans-serif;
            background: #f4f7f7;
            color: #293b3b;
        }
        header {
            background: #286d68;
            color: white;
            padding: 22px 7%;
        }
        header h1 { margin: 0; font-size: 23px; }
        header p { margin: 7px 0 0; }
        nav {
            background: white;
            padding: 15px 7%;
            border-bottom: 1px solid #dce5e3;
        }
        nav a {
            color: #286d68;
            text-decoration: none;
            font-weight: bold;
            margin-right: 22px;
        }
        main {
            width: 90%;
            max-width: 1100px;
            margin: 30px auto;
        }
        .tarjeta {
            background: white;
            padding: 22px;
            border-radius: 12px;
            margin-bottom: 20px;
            box-shadow: 0 2px 8px #0000000b;
        }
        h2 { color: #286d68; }
        .boton {
            display: inline-block;
            background: #286d68;
            color: white;
            padding: 11px 17px;
            border: none;
            border-radius: 7px;
            text-decoration: none;
            cursor: pointer;
            margin: 5px 3px;
        }
        .secundario { background: #668987; }
        .peligro { background: #a34d4d; }
        input, select, textarea {
            width: 100%;
            padding: 11px;
            margin: 7px 0 15px;
            border: 1px solid #cbd8d6;
            border-radius: 6px;
            font-size: 15px;
        }
        label { font-weight: bold; }
        table {
            width: 100%;
            border-collapse: collapse;
            background: white;
        }
        th, td {
            padding: 12px;
            border-bottom: 1px solid #e1e8e7;
            text-align: left;
        }
        th { background: #eaf2f0; }
        .mensaje {
            background: #e4f2ed;
            padding: 12px;
            border-radius: 7px;
            margin-bottom: 12px;
        }
        .dato {
            display: inline-block;
            background: #edf5f3;
            padding: 15px;
            border-radius: 8px;
            margin: 5px;
            min-width: 150px;
        }
        .dato strong {
            display: block;
            font-size: 20px;
            margin-top: 7px;
        }
        .estado { font-weight: bold; }
        @media(max-width:650px) {
            main { width: 94%; }
            nav a { display: inline-block; margin: 5px; }
            table { font-size: 12px; }
            th, td { padding: 7px; }
        }
    </style>
</head>
<body>
<header>
    <h1>Sistema de Seguimiento de Adherencia Nutricional</h1>
    <p>Control y evaluación del consumo alimentario de los pacientes</p>
</header>
<nav>
    <a href="/">Inicio</a>
    <a href="/pacientes/nuevo">Registrar paciente</a>
</nav>
<main>
    {% with mensajes = get_flashed_messages() %}
        {% for mensaje in mensajes %}
            <div class="mensaje">{{ mensaje }}</div>
        {% endfor %}
    {% endwith %}
    {{ contenido|safe }}
</main>
</body>
</html>
"""


def mostrar(contenido, **datos):
    return render_template_string(
        PLANTILLA,
        contenido=render_template_string(contenido, **datos)
    )


# PAGINA PRINCIPAL
@app.route("/")
def inicio():
    conexion = None
    cursor = None

    try:
        conexion = conectar()
        cursor = conexion.cursor(dictionary=True)

        cursor.execute("""
            SELECT *
            FROM pacientes
            ORDER BY id_paciente DESC
        """)
        pacientes = cursor.fetchall()

        contenido = """
        <div class="tarjeta">
            <h2>Panel principal</h2>
            <p>Administra los pacientes y consulta su seguimiento nutricional.</p>
            <a class="boton" href="/pacientes/nuevo">Registrar nuevo paciente</a>
        </div>

        <div class="tarjeta">
            <h2>Pacientes registrados</h2>
            {% if pacientes %}
            <table>
                <tr>
                    <th>Cédula</th>
                    <th>Nombre</th>
                    <th>Edad</th>
                    <th>Estado</th>
                    <th>Acción</th>
                </tr>
                {% for p in pacientes %}
                <tr>
                    <td>{{ p.cedula }}</td>
                    <td>{{ p.nombre_completo }}</td>
                    <td>{{ p.edad }}</td>
                    <td>{{ p.estado }}</td>
                    <td><a href="/pacientes/{{ p.id_paciente }}">Ver</a></td>
                </tr>
                {% endfor %}
            </table>
            {% else %}
            <p>Aún no existen pacientes registrados.</p>
            {% endif %}
        </div>
        """
        return mostrar(contenido, pacientes=pacientes)

    except Error as e:
        return mostrar("""
            <div class="tarjeta">
                <h2>Error de conexión con MySQL</h2>
                <p>{{ error }}</p>
                <p>Revisa la contraseña y el nombre de la base de datos.</p>
            </div>
        """, error=str(e))

    finally:
        if cursor:
            cursor.close()
        if conexion and conexion.is_connected():
            conexion.close()


# REGISTRAR PACIENTE
@app.route("/pacientes/nuevo", methods=["GET", "POST"])
def nuevo_paciente():
    if request.method == "POST":
        conexion = None
        cursor = None

        try:
            cedula = request.form["cedula"].strip()
            nombre = request.form["nombre"].strip()
            edad = int(request.form["edad"])
            peso = float(request.form["peso"])
            estatura = float(request.form["estatura"])

            if edad < 1 or peso <= 0 or estatura <= 0:
                raise ValueError("Los datos deben ser mayores que cero.")

            conexion = conectar()
            cursor = conexion.cursor()

            cursor.execute("""
                INSERT INTO pacientes
                (cedula, nombre_completo, edad, peso_kg,
                 estatura_m, fecha_registro, estado)
                VALUES (%s, %s, %s, %s, %s, %s, 'Activo')
            """, (
                cedula, nombre, edad, peso,
                estatura, date.today()
            ))

            conexion.commit()
            flash("Paciente registrado correctamente.")
            return redirect(url_for("inicio"))

        except Error as e:
            flash("No se pudo registrar el paciente: " + str(e))
        except (ValueError, KeyError):
            flash("Verifica que todos los datos estén correctamente ingresados.")
        finally:
            if cursor:
                cursor.close()
            if conexion and conexion.is_connected():
                conexion.close()

    contenido = """
    <div class="tarjeta">
        <h2>Registro de paciente</h2>
        <form method="POST">
            <label>Cédula</label>
            <input type="text" name="cedula" required>

            <label>Nombre completo</label>
            <input type="text" name="nombre" required>

            <label>Edad</label>
            <input type="number" name="edad" min="1" required>

            <label>Peso en kilogramos</label>
            <input type="number" name="peso" step="0.01" min="0.1" required>

            <label>Estatura en metros</label>
            <input type="number" name="estatura" step="0.01" min="0.1" required>

            <button class="boton" type="submit">Guardar paciente</button>
            <a class="boton secundario" href="/">Cancelar</a>
        </form>
    </div>
    """
    return mostrar(contenido)


# CONSULTAR PACIENTE E HISTORIAL
@app.route("/pacientes/<int:id_paciente>")
def detalle_paciente(id_paciente):
    conexion = None
    cursor = None

    try:
        conexion = conectar()
        cursor = conexion.cursor(dictionary=True)

        cursor.execute("""
            SELECT *
            FROM pacientes
            WHERE id_paciente = %s
        """, (id_paciente,))
        paciente = cursor.fetchone()

        if not paciente:
            return "Paciente no encontrado."

        imc, clasificacion_imc = calcular_imc(
            paciente["peso_kg"],
            paciente["estatura_m"],
            paciente["edad"]
        )

        cursor.execute("""
            SELECT *
            FROM registros_diarios
            WHERE id_paciente = %s
            ORDER BY fecha DESC, id_registro DESC
        """, (id_paciente,))
        registros = cursor.fetchall()

        contenido = """
        <div class="tarjeta">
            <h2>Información del paciente</h2>
            <p><strong>Cédula:</strong> {{ paciente.cedula }}</p>
            <p><strong>Nombre:</strong> {{ paciente.nombre_completo }}</p>
            <p><strong>Edad:</strong> {{ paciente.edad }} años</p>
            <p><strong>Peso:</strong> {{ paciente.peso_kg }} kg</p>
            <p><strong>Estatura:</strong> {{ paciente.estatura_m }} m</p>
            <p><strong>IMC:</strong> {{ imc }} kg/m²</p>
            <p><strong>Clasificación del IMC:</strong> {{ clasificacion_imc }}</p>
            <p><strong>Estado:</strong> {{ paciente.estado }}</p>

            <a class="boton" href="/registros/nuevo/{{ paciente.id_paciente }}">
                Registrar consumo diario
            </a>
            <a class="boton secundario" href="/pacientes/editar/{{ paciente.id_paciente }}">
                Modificar datos
            </a>
            <form method="POST" action="/pacientes/estado/{{ paciente.id_paciente }}"
                  style="display:inline;">
                <button class="boton peligro" type="submit">
                    Cambiar estado del paciente
                </button>
            </form>
        </div>

        <div class="tarjeta">
            <h2>Historial de seguimiento</h2>
            {% if registros %}
            <table>
                <tr>
                    <th>Fecha</th>
                    <th>Calorías consumidas</th>
                    <th>Ver resultado</th>
                </tr>
                {% for r in registros %}
                <tr>
                    <td>{{ r.fecha }}</td>
                    <td>{{ "%.2f"|format(r.consumo_carbohidratos * 4 + r.consumo_proteinas * 4 + r.consumo_grasas * 9) }} kcal</td>
                    <td><a href="/resultados/{{ r.id_registro }}">Consultar</a></td>
                </tr>
                {% endfor %}
            </table>
            {% else %}
            <p>Este paciente todavía no tiene registros diarios.</p>
            {% endif %}
        </div>
        """

        return mostrar(
            contenido,
            paciente=paciente,
            registros=registros,
            imc=imc,
            clasificacion_imc=clasificacion_imc
        )

    except Error as e:
        return mostrar("<div class='tarjeta'><h2>Error</h2><p>{{ error }}</p></div>",
                       error=str(e))
    finally:
        if cursor:
            cursor.close()
        if conexion and conexion.is_connected():
            conexion.close()


# MODIFICAR PACIENTE
@app.route("/pacientes/editar/<int:id_paciente>", methods=["GET", "POST"])
def editar_paciente(id_paciente):
    conexion = None
    cursor = None

    try:
        conexion = conectar()
        cursor = conexion.cursor(dictionary=True)

        if request.method == "POST":
            edad = int(request.form["edad"])
            peso = float(request.form["peso"])
            estatura = float(request.form["estatura"])

            if edad < 1 or peso <= 0 or estatura <= 0:
                raise ValueError("Los datos deben ser mayores que cero.")

            cursor.execute("""
                UPDATE pacientes
                SET cedula=%s, nombre_completo=%s, edad=%s,
                    peso_kg=%s, estatura_m=%s
                WHERE id_paciente=%s
            """, (
                request.form["cedula"],
                request.form["nombre"],
                edad,
                peso,
                estatura,
                id_paciente
            ))
            conexion.commit()
            flash("Datos del paciente actualizados.")
            return redirect(url_for("detalle_paciente", id_paciente=id_paciente))

        cursor.execute("""
            SELECT * FROM pacientes WHERE id_paciente=%s
        """, (id_paciente,))
        paciente = cursor.fetchone()

        if not paciente:
            return "Paciente no encontrado."

        contenido = """
        <div class="tarjeta">
            <h2>Modificar paciente</h2>
            <form method="POST">
                <label>Cédula</label>
                <input name="cedula" value="{{ paciente.cedula }}" required>

                <label>Nombre completo</label>
                <input name="nombre" value="{{ paciente.nombre_completo }}" required>

                <label>Edad</label>
                <input type="number" name="edad" value="{{ paciente.edad }}" min="1" required>

                <label>Peso en kilogramos</label>
                <input type="number" step="0.01" name="peso"
                       value="{{ paciente.peso_kg }}" min="0.1" required>

                <label>Estatura en metros</label>
                <input type="number" step="0.01" name="estatura"
                       value="{{ paciente.estatura_m }}" min="0.1" required>

                <button class="boton" type="submit">Guardar cambios</button>
            </form>
        </div>
        """
        return mostrar(contenido, paciente=paciente)

    except (Error, ValueError) as e:
        if conexion:
            conexion.rollback()
        return mostrar("<div class='tarjeta'><h2>Error</h2><p>{{ error }}</p></div>",
                       error=str(e))
    finally:
        if cursor:
            cursor.close()
        if conexion and conexion.is_connected():
            conexion.close()


# CAMBIAR ESTADO SIN ELIMINAR HISTORIAL
@app.route("/pacientes/estado/<int:id_paciente>", methods=["POST"])
def cambiar_estado(id_paciente):
    conexion = None
    cursor = None

    try:
        conexion = conectar()
        cursor = conexion.cursor(dictionary=True)

        cursor.execute("""
            SELECT estado FROM pacientes WHERE id_paciente=%s
        """, (id_paciente,))
        paciente = cursor.fetchone()

        if not paciente:
            flash("Paciente no encontrado.")
        else:
            nuevo_estado = (
                "Inactivo" if paciente["estado"] == "Activo" else "Activo"
            )
            cursor.execute("""
                UPDATE pacientes SET estado=%s WHERE id_paciente=%s
            """, (nuevo_estado, id_paciente))
            conexion.commit()
            flash("Estado del paciente actualizado: " + nuevo_estado)

        return redirect(url_for("detalle_paciente", id_paciente=id_paciente))

    except Error as e:
        flash("Error al cambiar el estado: " + str(e))
        return redirect(url_for("inicio"))
    finally:
        if cursor:
            cursor.close()
        if conexion and conexion.is_connected():
            conexion.close()


# REGISTRAR CONSUMO DIARIO
@app.route("/registros/nuevo/<int:id_paciente>", methods=["GET", "POST"])
def nuevo_registro(id_paciente):
    conexion = None
    cursor = None

    try:
        conexion = conectar()
        cursor = conexion.cursor(dictionary=True)

        cursor.execute("""
            SELECT * FROM pacientes WHERE id_paciente=%s
        """, (id_paciente,))
        paciente = cursor.fetchone()

        if not paciente:
            return "Paciente no encontrado."

        if paciente["estado"] != "Activo":
            return "El paciente está inactivo y no puede recibir nuevos registros."

        if request.method == "POST":
            fecha = request.form["fecha"]
            alimentos = request.form["alimentos"]

            meta_calorias = float(request.form["meta_calorias"])
            meta_carbohidratos = float(request.form["meta_carbohidratos"])
            meta_proteinas = float(request.form["meta_proteinas"])
            meta_grasas = float(request.form["meta_grasas"])

            consumo_carbohidratos = float(request.form["consumo_carbohidratos"])
            consumo_proteinas = float(request.form["consumo_proteinas"])
            consumo_grasas = float(request.form["consumo_grasas"])

            if min(meta_calorias, meta_carbohidratos, meta_proteinas, meta_grasas) <= 0:
                raise ValueError("Las metas nutricionales deben ser mayores que cero.")

            if min(consumo_carbohidratos, consumo_proteinas, consumo_grasas) < 0:
                raise ValueError("Los consumos no pueden ser negativos.")

            cursor.execute("""
                INSERT INTO registros_diarios (
                    id_paciente, fecha, alimentos_consumidos,
                    meta_carbohidratos, meta_proteinas, meta_grasas,
                    consumo_carbohidratos, consumo_proteinas, consumo_grasas,
                    meta_calorias
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                id_paciente, fecha, alimentos,
                meta_carbohidratos, meta_proteinas, meta_grasas,
                consumo_carbohidratos, consumo_proteinas, consumo_grasas,
                meta_calorias
            ))

            conexion.commit()
            id_registro = cursor.lastrowid
            flash("Registro diario guardado correctamente.")
            return redirect(url_for("resultados", id_registro=id_registro))

        contenido = """
        <div class="tarjeta">
            <h2>Registro diario de consumo</h2>
            <p><strong>Paciente:</strong> {{ paciente.nombre_completo }}</p>
            <form method="POST">
                <label>Fecha del registro</label>
                <input type="date" name="fecha" value="{{ hoy }}" required>

                <label>Alimentos consumidos</label>
                <textarea name="alimentos" rows="3"
                          placeholder="Describe los alimentos consumidos"></textarea>

                <h3>Metas nutricionales</h3>
                <label>Meta de calorías (kcal)</label>
                <input type="number" step="0.01" min="0.01"
                       name="meta_calorias" value="1800" required>

                <label>Meta de carbohidratos (g)</label>
                <input type="number" step="0.01" min="0.01"
                       name="meta_carbohidratos" required>

                <label>Meta de proteínas (g)</label>
                <input type="number" step="0.01" min="0.01"
                       name="meta_proteinas" required>

                <label>Meta de grasas (g)</label>
                <input type="number" step="0.01" min="0.01"
                       name="meta_grasas" required>

                <h3>Consumo real del paciente</h3>
                <label>Carbohidratos consumidos (g)</label>
                <input type="number" step="0.01" min="0"
                       name="consumo_carbohidratos" required>

                <label>Proteínas consumidas (g)</label>
                <input type="number" step="0.01" min="0"
                       name="consumo_proteinas" required>

                <label>Grasas consumidas (g)</label>
                <input type="number" step="0.01" min="0"
                       name="consumo_grasas" required>

                <button class="boton" type="submit">Guardar registro y calcular</button>
                <a class="boton secundario" href="/pacientes/{{ paciente.id_paciente }}">
                    Cancelar
                </a>
            </form>
        </div>
        """
        return mostrar(contenido, paciente=paciente, hoy=date.today().isoformat())

    except (Error, ValueError, KeyError) as e:
        if conexion:
            conexion.rollback()
        return mostrar("<div class='tarjeta'><h2>Error</h2><p>{{ error }}</p></div>",
                       error=str(e))
    finally:
        if cursor:
            cursor.close()
        if conexion and conexion.is_connected():
            conexion.close()


# CALCULAR Y MOSTRAR RESULTADOS
@app.route("/resultados/<int:id_registro>")
def resultados(id_registro):
    conexion = None
    cursor = None

    try:
        conexion = conectar()
        cursor = conexion.cursor(dictionary=True)

        cursor.execute("""
            SELECT r.*, p.nombre_completo, p.cedula,
                   p.peso_kg, p.estatura_m, p.edad
            FROM registros_diarios r
            INNER JOIN pacientes p
            ON r.id_paciente = p.id_paciente
            WHERE r.id_registro=%s
        """, (id_registro,))

        r = cursor.fetchone()

        if not r:
            return "Registro no encontrado."

        imc, clasificacion_imc = calcular_imc(
            r["peso_kg"],
            r["estatura_m"],
            r["edad"]
        )

        kcal_consumidas = (
            float(r["consumo_carbohidratos"]) * 4
            + float(r["consumo_proteinas"]) * 4
            + float(r["consumo_grasas"]) * 9
        )

        meta_kcal = float(r["meta_calorias"])
        meta_c = float(r["meta_carbohidratos"])
        meta_p = float(r["meta_proteinas"])
        meta_g = float(r["meta_grasas"])

        consumo_c = float(r["consumo_carbohidratos"])
        consumo_p = float(r["consumo_proteinas"])
        consumo_g = float(r["consumo_grasas"])

        porc_kcal = kcal_consumidas / meta_kcal * 100
        porc_c = consumo_c / meta_c * 100
        porc_p = consumo_p / meta_p * 100
        porc_g = consumo_g / meta_g * 100

        adherencia_global = porc_kcal

        def diagnostico(porcentaje):
            if porcentaje < 75:
                return "Consumo insuficiente"
            elif porcentaje < 90:
                return "Adherencia aceptable"
            elif porcentaje <= 110:
                return "Adherencia óptima"
            else:
                return "Consumo excesivo"

        contenido = """
        <div class="tarjeta">
            <h2>Resultados del seguimiento nutricional</h2>
            <p><strong>Paciente:</strong> {{ r.nombre_completo }}</p>
            <p><strong>Cédula:</strong> {{ r.cedula }}</p>
            <p><strong>Fecha:</strong> {{ r.fecha }}</p>

            <div class="dato">
                Índice de masa corporal (IMC)
                <strong>{{ imc }} kg/m²</strong>
                {{ clasificacion_imc }}
            </div>

            <div class="dato">
                Calorías consumidas
                <strong>{{ "%.2f"|format(kcal) }} kcal</strong>
            </div>
            <div class="dato">
                Meta calórica
                <strong>{{ "%.2f"|format(meta_kcal) }} kcal</strong>
            </div>
            <div class="dato">
                Adherencia calórica
                <strong>{{ "%.2f"|format(porc_kcal) }}%</strong>
            </div>
            <div class="dato">
                Adherencia global
                <strong>{{ "%.2f"|format(global_) }}%</strong>
            </div>
        </div>

        <div class="tarjeta">
            <h2>Evaluación de macronutrientes</h2>
            <table>
                <tr>
                    <th>Nutriente</th>
                    <th>Meta</th>
                    <th>Consumido</th>
                    <th>Diferencia</th>
                    <th>Adherencia</th>
                    <th>Diagnóstico</th>
                </tr>
                <tr>
                    <td>Carbohidratos</td>
                    <td>{{ meta_c }} g</td>
                    <td>{{ consumo_c }} g</td>
                    <td>{{ "%.2f"|format(consumo_c-meta_c) }} g</td>
                    <td>{{ "%.2f"|format(porc_c) }}%</td>
                    <td>{{ diag_c }}</td>
                </tr>
                <tr>
                    <td>Proteínas</td>
                    <td>{{ meta_p }} g</td>
                    <td>{{ consumo_p }} g</td>
                    <td>{{ "%.2f"|format(consumo_p-meta_p) }} g</td>
                    <td>{{ "%.2f"|format(porc_p) }}%</td>
                    <td>{{ diag_p }}</td>
                </tr>
                <tr>
                    <td>Grasas</td>
                    <td>{{ meta_g }} g</td>
                    <td>{{ consumo_g }} g</td>
                    <td>{{ "%.2f"|format(consumo_g-meta_g) }} g</td>
                    <td>{{ "%.2f"|format(porc_g) }}%</td>
                    <td>{{ diag_g }}</td>
                </tr>
            </table>
        </div>

        <div class="tarjeta">
            <h2>Diagnóstico general</h2>
            <p><strong>Adherencia global:</strong> {{ "%.2f"|format(global_) }}%</p>
            <p><strong>Resultado:</strong> {{ diag_global }}</p>
            <p>{{ mensaje }}</p>
            <a class="boton" href="/pacientes/{{ r.id_paciente }}">Volver al paciente</a>
            <a class="boton secundario" href="/">Inicio</a>
        </div>
        """

        return mostrar(
            contenido,
            r=r,
            imc=imc,
            clasificacion_imc=clasificacion_imc,
            kcal=kcal_consumidas,
            meta_kcal=meta_kcal,
            porc_kcal=porc_kcal,
            global_=adherencia_global,
            meta_c=meta_c,
            meta_p=meta_p,
            meta_g=meta_g,
            consumo_c=consumo_c,
            consumo_p=consumo_p,
            consumo_g=consumo_g,
            porc_c=porc_c,
            porc_p=porc_p,
            porc_g=porc_g,
            diag_c=diagnostico(porc_c),
            diag_p=diagnostico(porc_p),
            diag_g=diagnostico(porc_g),
            diag_global=diagnostico(adherencia_global),
            mensaje=(
                "El consumo se encuentra por debajo de las metas establecidas."
                if adherencia_global < 90 else
                "El consumo se encuentra dentro o por encima del rango esperado. "
                "Revisa cada nutriente para identificar posibles excesos."
            )
        )

    except Error as e:
        return mostrar("<div class='tarjeta'><h2>Error</h2><p>{{ error }}</p></div>",
                       error=str(e))
    finally:
        if cursor:
            cursor.close()
        if conexion and conexion.is_connected():
            conexion.close()


# INICIAR APLICACION
if __name__ == "__main__":
    app.run(debug=True)