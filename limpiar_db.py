from pymongo import MongoClient

# Tu conexión original
client = MongoClient("mongodb+srv://banano-admin:11junio2008@bananoluxury.rzfnqjt.mongodb.net/?appName=BananoLuxury")
db = client['BananoLuxury']
collection = db['joyeros_collection']

print("Conectado a MongoDB Atlas")
print(f"Colección: {collection.name}")

# 1. Eliminar documentos con id null o vacío
result = collection.delete_many({"id": None})
print(f"✅ Documentos con id=None eliminados: {result.deleted_count}")

result = collection.delete_many({"id": ""})
print(f"✅ Documentos con id='' eliminados: {result.deleted_count}")

# 2. Eliminar el índice existente si hay problemas
try:
    collection.drop_index("id_1")
    print("✅ Índice antiguo eliminado")
except Exception as e:
    print(f"⚠️ No se pudo eliminar el índice: {e}")

# 3. Contar documentos restantes
count = collection.count_documents({})
print(f"📊 Total de documentos en la colección: {count}")

# 4. Ver primeros documentos
print("\nPrimeros 5 documentos:")
for doc in collection.find().limit(5):
    print(f"  ID: {doc.get('id')}, Nombre: {doc.get('nombre', 'N/A')}")

# 5. Ahora crear el índice único
try:
    collection.create_index("id", unique=True)
    print("\n✅ Índice único creado exitosamente en campo 'id'")
except Exception as e:
    print(f"\n❌ Error creando índice: {e}")

print("\n🎉 Limpieza completada!")