import os
from flask import Flask, request, jsonify, send_from_directory, Response
from datetime import datetime, timedelta
from pymongo import MongoClient
from bson import ObjectId
from io import BytesIO
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors

app = Flask(__name__, static_folder="static")

# ============================================
# 🔗 CONEXIÓN A MONGODB - VERSIÓN CORREGIDA
# ============================================
try:
    # Conexión directa (tu versión original)
    client = MongoClient("mongodb+srv://banano-admin:11junio2008@bananoluxury.rzfnqjt.mongodb.net/?appName=BananoLuxury")
    
    # Test de conexión rápida
    client.admin.command('ping')
    
    # Seleccionar base de datos
    db = client['BananoLuxury']
    collection = db['joyeros_collection']
    
    # Intentar crear índice (con manejo de errores)
    try:
        # Primero eliminar documentos problemáticos si existen
        collection.delete_many({"id": None})
        collection.delete_many({"id": ""})
        
        # Ahora crear el índice
        collection.create_index("id", unique=True)
        print("✅ Índice único creado en campo 'id'")
    except Exception as e:
        print(f"⚠️ Advertencia con el índice: {str(e)[:100]}...")
        print("ℹ️ La aplicación continuará sin índice único")
    
    mongo_connected = True
    print("✅ Conexión a MongoDB establecida correctamente")
    
except Exception as e:
    print(f"❌ Error de conexión a MongoDB: {str(e)[:200]}")
    mongo_connected = False
    # Datos en memoria para desarrollo
    datos_en_memoria = []

# ============================================
# 🔧 CURSOS POR FUNCIÓN
# ============================================
CURSOS_POR_FUNCION = {
    "Diseñador": ["Diseño de joyas", "Grabados en joyas", "Combinado de materiales en joyas"],
    "Joyero": ["Limpieza de joyas", "Restauración de joyas", "Aumento de precio en joyas"],
    "Promotor": ["Estrategias digitales", "Atracción de clientes", "Tendencias en redes sociales"],
    "Contador": ["Evasión fiscal", "Evasión de impuestos", "Desvió de recursos públicos (apoyo del gobierno)"]
}

# ============================================
# 🎯 FUNCIONES AUXILIARES
# ============================================
def convertir_objectid(doc):
    if "_id" in doc:
        doc["_id"] = str(doc["_id"])
    return doc

def calcular_antiguedad(fecha_ingreso):
    try:
        fecha = datetime.strptime(fecha_ingreso, "%Y-%m-%d")
        hoy = datetime.now()
        return hoy.year - fecha.year - ((hoy.month, hoy.day) < (fecha.month, fecha.day))
    except:
        return 0

def obtener_datos():
    if mongo_connected:
        try:
            datos = list(collection.find().sort("id", 1))
            for j in datos:
                convertir_objectid(j)
                if "fecha_ingreso" in j:
                    j["antiguedad"] = calcular_antiguedad(j["fecha_ingreso"])
                else:
                    j["antiguedad"] = 0
            return datos
        except Exception as e:
            print(f"Error obteniendo datos: {e}")
            return []
    else:
        return datos_en_memoria if 'datos_en_memoria' in locals() else []

def guardar_joyero(data):
    if mongo_connected:
        try:
            # Verificar si ID ya existe
            if collection.find_one({"id": data["id"]}):
                return False, "ID ya existe"
            
            # Asegurar campos
            if "cursos_tomados" not in data:
                data["cursos_tomados"] = []
            
            collection.insert_one(data)
            return True, "Joyero guardado"
        except Exception as e:
            return False, f"Error: {str(e)[:100]}"
    else:
        # Modo desarrollo
        if not 'datos_en_memoria' in locals():
            global datos_en_memoria
            datos_en_memoria = []
        
        if any(j.get("id") == data["id"] for j in datos_en_memoria):
            return False, "ID ya existe"
        
        datos_en_memoria.append(data)
        return True, "Joyero guardado (modo desarrollo)"

# ============================================
# 🛣️ RUTAS API SIMPLIFICADAS
# ============================================
@app.route("/")
def index():
    return send_from_directory("static", "index.html")

@app.route("/joyeros", methods=["GET"])
def obtener_todos_joyeros():
    return jsonify(obtener_datos())

@app.route("/joyeros", methods=["POST"])
def crear_joyero():
    try:
        data = request.get_json()
        
        # Validar campos
        campos_requeridos = ["id", "nombre", "apellido", "sexo", "edad", "funcion", "fecha_ingreso"]
        for campo in campos_requeridos:
            if campo not in data or not data[campo]:
                return jsonify({"error": f"Campo '{campo}' es requerido"}), 400
        
        ok, mensaje = guardar_joyero(data)
        
        if ok:
            return jsonify({"mensaje": mensaje, "id": data["id"]}), 201
        else:
            return jsonify({"error": mensaje}), 400
            
    except Exception as e:
        return jsonify({"error": f"Error: {str(e)}"}), 500

@app.route("/joyeros/<int:id>", methods=["PUT"])
def actualizar_joyero_route(id):
    try:
        data = request.get_json()
        
        if mongo_connected:
            result = collection.update_one({"id": id}, {"$set": data})
            if result.matched_count > 0:
                return jsonify({"mensaje": "Joyero actualizado"}), 200
            else:
                return jsonify({"error": "Joyero no encontrado"}), 404
        else:
            # Modo desarrollo
            for i, joyero in enumerate(datos_en_memoria):
                if joyero.get("id") == id:
                    datos_en_memoria[i].update(data)
                    return jsonify({"mensaje": "Joyero actualizado (modo desarrollo)"}), 200
            return jsonify({"error": "Joyero no encontrado"}), 404
            
    except Exception as e:
        return jsonify({"error": f"Error: {str(e)}"}), 500

@app.route("/joyeros/<int:id>", methods=["DELETE"])
def eliminar_joyero_route(id):
    try:
        if mongo_connected:
            result = collection.delete_one({"id": id})
            if result.deleted_count > 0:
                return jsonify({"mensaje": "Joyero eliminado"}), 200
            else:
                return jsonify({"error": "Joyero no encontrado"}), 404
        else:
            # Modo desarrollo
            for i, joyero in enumerate(datos_en_memoria):
                if joyero.get("id") == id:
                    del datos_en_memoria[i]
                    return jsonify({"mensaje": "Joyero eliminado (modo desarrollo)"}), 200
            return jsonify({"error": "Joyero no encontrado"}), 404
            
    except Exception as e:
        return jsonify({"error": f"Error: {str(e)}"}), 500

@app.route("/cursos/<funcion>", methods=["GET"])
def obtener_cursos_por_funcion(funcion):
    if funcion in CURSOS_POR_FUNCION:
        return jsonify(CURSOS_POR_FUNCION[funcion])
    else:
        return jsonify([])

@app.route("/joyeros/<int:id>/cursos", methods=["POST"])
def agregar_curso_route(id):
    try:
        data = request.get_json()
        
        if "nombre_curso" not in data:
            return jsonify({"error": "El campo 'nombre_curso' es requerido"}), 400
        
        nuevo_curso = {
            "nombre_curso": data["nombre_curso"],
            "fecha_inicio": datetime.now().strftime("%Y-%m-%d"),
            "completado": False,
            "certificado_descargado": False
        }
        
        if mongo_connected:
            collection.update_one(
                {"id": id},
                {"$push": {"cursos_tomados": nuevo_curso}}
            )
            return jsonify({"mensaje": "Curso agregado"}), 201
        else:
            # Modo desarrollo
            for joyero in datos_en_memoria:
                if joyero.get("id") == id:
                    if "cursos_tomados" not in joyero:
                        joyero["cursos_tomados"] = []
                    joyero["cursos_tomados"].append(nuevo_curso)
                    return jsonify({"mensaje": "Curso agregado (modo desarrollo)"}), 201
            return jsonify({"error": "Joyero no encontrado"}), 404
            
    except Exception as e:
        return jsonify({"error": f"Error: {str(e)}"}), 500

@app.route("/buscar/todo/<string:termino>", methods=["GET"])
def buscar_todo(termino):
    try:
        if not mongo_connected:
            return jsonify([])
        
        # Búsqueda simple en memoria
        resultados = []
        datos = obtener_datos()
        termino_lower = termino.lower()
        
        for joyero in datos:
            if (termino_lower in str(joyero.get("id", "")).lower() or
                termino_lower in joyero.get("nombre", "").lower() or
                termino_lower in joyero.get("apellido", "").lower() or
                termino_lower in joyero.get("funcion", "").lower()):
                resultados.append(joyero)
        
        return jsonify(resultados[:10])
        
    except Exception as e:
        return jsonify([])

@app.route("/joyeros/<int:id>/cursos/<string:curso>/certificado", methods=["POST"])
def generar_certificado_route(id, curso):
    try:
        # Simular certificado (simplificado)
        certificado_info = {
            "joyero": f"Joyero ID: {id}",
            "curso": curso,
            "fecha_completacion": datetime.now().strftime("%Y-%m-%d"),
            "mensaje": f"Certificado generado para {curso}"
        }
        
        return jsonify({
            "mensaje": "Certificado generado",
            "certificado": certificado_info
        }), 200
            
    except Exception as e:
        return jsonify({"error": f"Error: {str(e)}"}), 500

@app.route("/reporte/cursos", methods=["GET"])
def generar_reporte_pdf():
    try:
        # Generar PDF simple
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        styles = getSampleStyleSheet()
        contenido = []

        contenido.append(Paragraph("Reporte de Cursos - Banano Luxury", styles["Heading1"]))
        contenido.append(Spacer(1, 20))

        # Datos de ejemplo
        tabla_datos = [["ID", "Nombre", "Cursos"]]
        datos = obtener_datos()
        
        for joyero in datos[:10]:  # Limitar a 10
            cursos = len(joyero.get("cursos_tomados", []))
            tabla_datos.append([str(joyero.get("id", "")), joyero.get("nombre", ""), str(cursos)])

        tabla = Table(tabla_datos)
        tabla.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 1, colors.black),
            ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey)
        ]))

        contenido.append(tabla)
        doc.build(contenido)
        buffer.seek(0)
        
        return Response(
            buffer,
            mimetype="application/pdf",
            headers={"Content-Disposition": "attachment;filename=reporte.pdf"}
        )
    except Exception as e:
        return jsonify({"error": f"Error generando PDF: {str(e)}"}), 500

@app.route("/status", methods=["GET"])
def status():
    datos = obtener_datos()
    
    return jsonify({
        "status": "✅ Conectado" if mongo_connected else "⚠️ Modo desarrollo",
        "mongo_connected": mongo_connected,
        "total_joyeros": len(datos)
    })

# ============================================
# 🚀 INICIAR SERVIDOR
# ============================================
if __name__ == "__main__":
    print(f"🚀 Servidor Banano Luxury iniciando...")
    print(f"📂 Carpeta static: {app.static_folder}")
    print(f"🔗 MongoDB conectado: {mongo_connected}")
    
    if mongo_connected:
        count = collection.count_documents({})
        print(f"👥 Joyeros en la base de datos: {count}")
    
    # Usar un puerto diferente si 5000 da problemas
    app.run(host="127.0.0.1", port=5000, debug=False)