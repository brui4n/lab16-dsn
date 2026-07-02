import json
import os
import boto3
from decimal import Decimal
from botocore.exceptions import ClientError

# Inicializar el recurso de DynamoDB.
# Si se especifica la variable de entorno DYNAMODB_ENDPOINT (por ejemplo, para pruebas locales), la usamos.
DYNAMODB_ENDPOINT = os.environ.get('DYNAMODB_ENDPOINT')
if DYNAMODB_ENDPOINT:
    dynamodb = boto3.resource('dynamodb', endpoint_url=DYNAMODB_ENDPOINT)
else:
    dynamodb = boto3.resource('dynamodb')

# Nombre de la tabla de DynamoDB
TABLE_NAME = os.environ.get('TABLE_NAME', 'EstudiantesEvento')
table = dynamodb.Table(TABLE_NAME)

# Helper para serializar tipos Decimal de DynamoDB a JSON
class DecimalEncoder(json.JSONEncoder):
    def default(self, o):
        if isinstance(o, Decimal):
            return int(o) if o % 1 == 0 else float(o)
        return super(DecimalEncoder, self).default(o)

def build_response(status_code, body):
    """
    Construye una respuesta compatible con API Gateway Proxy Integration.
    Incluye cabeceras CORS para permitir consumo desde navegadores.
    """
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token",
            "Access-Control-Allow-Methods": "GET,POST,DELETE,OPTIONS"
        },
        "body": json.dumps(body, cls=DecimalEncoder, ensure_ascii=False)
    }

def lambda_handler(event, context):
    """
    Función controladora principal que procesa las solicitudes de API Gateway.
    """
    print("Evento recibido:", json.dumps(event))
    
    # Obtener el método HTTP y la ruta/recurso de la solicitud
    http_method = event.get('httpMethod')
    path_parameters = event.get('pathParameters') or {}
    student_id = path_parameters.get('id')
    
    # Manejar solicitud OPTIONS para CORS
    if http_method == 'OPTIONS':
        return build_response(200, {"mensaje": "CORS habilitado"})
        
    try:
        if http_method == 'POST':
            return registrar_estudiante(event)
            
        elif http_method == 'GET':
            if student_id:
                return consultar_estudiante(student_id)
            else:
                return listar_estudiantes()
                
        elif http_method == 'DELETE':
            if student_id:
                return eliminar_estudiante(student_id)
            else:
                return build_response(400, {"mensaje": "ID de estudiante es requerido para eliminación"})
                
        else:
            return build_response(405, {"mensaje": f"Método {http_method} no permitido"})
            
    except ClientError as e:
        print("Error de AWS DynamoDB:", e.response['Error']['Message'])
        return build_response(500, {"mensaje": "Error interno al acceder a la base de datos", "detalle": e.response['Error']['Message']})
    except Exception as e:
        print("Error inesperado:", str(e))
        return build_response(500, {"mensaje": "Error interno del servidor", "detalle": str(e)})

def registrar_estudiante(event):
    """
    Registra un nuevo estudiante en DynamoDB.
    Valida que todos los campos requeridos estén presentes.
    """
    body_str = event.get('body')
    if not body_str:
        return build_response(400, {"mensaje": "El cuerpo de la solicitud (body) está vacío"})
        
    try:
        datos = json.loads(body_str)
    except json.JSONDecodeError:
        return build_response(400, {"mensaje": "El cuerpo de la solicitud no es un JSON válido"})
        
    # Validar campos obligatorios
    campos_obligatorios = ['id', 'nombres', 'apellidos', 'correo', 'carrera', 'ciclo', 'fechaRegistro']
    campos_faltantes = [campo for campo in campos_obligatorios if campo not in datos or not str(datos[campo]).strip()]
    
    if campos_faltantes:
        return build_response(400, {
            "mensaje": "Faltan campos obligatorios en el registro",
            "campos_faltantes": campos_faltantes
        })
        
    # Insertar en DynamoDB
    table.put_item(Item={
        'id': str(datos['id']),
        'nombres': str(datos['nombres']),
        'apellidos': str(datos['apellidos']),
        'correo': str(datos['correo']),
        'carrera': str(datos['carrera']),
        'ciclo': str(datos['ciclo']),
        'fechaRegistro': str(datos['fechaRegistro'])
    })
    
    return build_response(201, {
        "mensaje": "Estudiante registrado correctamente",
        "id": datos['id']
    })

def listar_estudiantes():
    """
    Lista todos los estudiantes registrados en la tabla DynamoDB.
    """
    response = table.scan()
    estudiantes = response.get('Items', [])
    
    # Manejar paginación en caso de haber más de 1MB de datos
    while 'LastEvaluatedKey' in response:
        response = table.scan(ExclusiveStartKey=response['LastEvaluatedKey'])
        estudiantes.extend(response.get('Items', []))
        
    return build_response(200, estudiantes)

def consultar_estudiante(student_id):
    """
    Busca un estudiante específico en la tabla DynamoDB mediante su clave primaria 'id'.
    """
    response = table.get_item(Key={'id': student_id})
    estudiante = response.get('Item')
    
    if not estudiante:
        return build_response(404, {"mensaje": "No se encontró el estudiante solicitado"})
        
    return build_response(200, estudiante)

def eliminar_estudiante(student_id):
    """
    Elimina un estudiante de la tabla DynamoDB usando su clave primaria 'id'.
    """
    response_check = table.get_item(Key={'id': student_id})
    if 'Item' not in response_check:
        return build_response(404, {"mensaje": "No se encontró el estudiante solicitado para eliminar"})
        
    table.delete_item(Key={'id': student_id})
    
    return build_response(200, {
        "mensaje": "Estudiante eliminado correctamente",
        "id": student_id
    })
