<div style="page-break-after: always; text-align: center; margin: 0; padding: 0;">
    <img src="./imagenes/caratula.png" style="width: 100%; height: auto; max-height: 95vh; object-fit: contain; display: block; margin: 0 auto;" alt="Carátula del Informe" />
</div>

## 2. Descripción del Problema

La institución educativa **Tecsup Cloud Academy** organiza el evento académico **Cloud Innovation Day**, el cual requiere el registro y consulta ágil de los estudiantes inscritos. Actualmente, este registro se realiza manualmente mediante hojas de cálculo, lo que genera los siguientes inconvenientes operativos:
1.  **Duplicidad de Datos:** Falta de restricciones automáticas para evitar que un estudiante se registre más de una vez.
2.  **Pérdida de Información:** Vulnerabilidad inherente a la edición colaborativa y no protegida de hojas de cálculo tradicionales.
3.  **Dificultad para Consultar en Tiempo Real:** Dificultad para obtener listas actualizadas al instante y consultar inscritos específicos de forma eficiente.

### Propuesta de Solución
Para resolver esta problemática, se plantea el diseño e implementación de una aplicación web serverless (sin servidores) sobre AWS. La lógica de negocio está escrita en Python y se ejecuta en **AWS Lambda**, los datos estructurados se almacenan en una base de datos NoSQL administrada como **Amazon DynamoDB**, y la exposición de las operaciones RESTful se realiza a través de **Amazon API Gateway**, permitiendo realizar registros, consultas y eliminaciones en tiempo real de forma segura y escalable.

---

## 3. Diagrama de Arquitectura

El flujo de comunicación sigue un modelo serverless clásico de tres capas (Presentación/Cliente, API Gateway, Cómputo Lambda y Almacenamiento DynamoDB) junto con la monitorización nativa en CloudWatch:

![Diagrama de Arquitectura Serverless](./imagenes/diagrama.png)

### Explicación de los Componentes:
*   **Cliente (Postman / Thunder Client):** Envía peticiones HTTP (POST, GET, DELETE) a los endpoints expuestos por API Gateway.
*   **Amazon API Gateway:** Actúa como punto de entrada de la API REST, enrutando las peticiones entrantes hacia la función AWS Lambda mediante la integración Proxy de API Gateway.
*   **AWS Lambda:** Ejecuta el código de negocio escrito en Python de forma reactiva y bajo demanda, procesando la solicitud del cliente e interactuando con la base de datos DynamoDB.
*   **Amazon DynamoDB:** Almacena de forma persistente los registros de estudiantes inscritos bajo un modelo NoSQL clave-valor altamente eficiente, utilizando `id` como clave primaria de partición.
*   **Amazon CloudWatch Logs:** Captura los registros (`stdout`/`print`) generados por la función Lambda para auditoría y depuración en tiempo real.

---

## 4. Configuración de la Infraestructura en AWS y Evidencias de Despliegue

A continuación se detallan las configuraciones aplicadas en la consola de AWS para desplegar la arquitectura serverless que da soporte a la aplicación.

### 4.1 Permisos de Seguridad (AWS IAM)
Para garantizar la seguridad de la infraestructura y aplicar el principio de menor privilegio, se creó un rol de ejecución para la función Lambda denominado `LambdaDynamoDBCrudRole`. A este rol se le adjuntaron las siguientes políticas administradas:
*   `AmazonDynamoDBFullAccess`: Permite que la función realice operaciones CRUD sobre las tablas de DynamoDB.
*   `AWSLambdaBasicExecutionRole`: Permite a la Lambda escribir logs en los Log Groups de CloudWatch.

*Evidencia de configuración de Rol IAM:*
![Configuración de Rol IAM](./imagenes/dsn-iam.png)

---

### 4.2 Base de Datos NoSQL (Amazon DynamoDB)
Se aprovisionó una base de datos NoSQL de Amazon DynamoDB con las siguientes especificaciones:
*   **Nombre de la tabla:** `EstudiantesEvento`
*   **Clave primaria de partición (Partition Key):** `id` (Tipo String)
*   **Capacidad de lectura/escritura:** Provisionada por defecto (Read capacity units: 5, Write capacity units: 5).

*Evidencia de la tabla creada en DynamoDB:*
![Estructura de la tabla EstudiantesEvento](./imagenes/dsn-dynamoTabla.png)

---

### 4.3 Cómputo Serverless (AWS Lambda)
Se implementó y desplegó la lógica de negocio en una función de AWS Lambda con los siguientes parámetros:
*   **Nombre de la función:** `registro-estudiantes-function`
*   **Runtime (Entorno de ejecución):** `Python 3.12`
*   **Rol de ejecución asignado:** `LambdaDynamoDBCrudRole`

El código fuente unifica las operaciones de negocio interactuando directamente con DynamoDB mediante el SDK `boto3`.

*Evidencia de la función Lambda desplegada en AWS:*
![Código de la función Lambda desplegado](./imagenes/dsn-lambda.png)

---

### 4.4 API REST Gateway (Amazon API Gateway)
Se configuró una API REST en Amazon API Gateway con integración tipo **Lambda Proxy** en todas sus rutas para enrutar los payloads de las peticiones directamente a nuestra función Lambda:
*   **Nombre de la API:** `RegistroEstudiantesAPI`
*   **Recurso `/estudiantes`:** Soporta los métodos `POST` (registro) y `GET` (listar todo).
*   **Recurso `/estudiantes/{id}`:** Soporta los métodos `GET` (consulta por ID) y `DELETE` (eliminación por ID).
*   **CORS:** Habilitado para permitir solicitudes cruzadas desde cualquier origen.

*Evidencia de los recursos y métodos configurados en API Gateway:*
![Recursos y métodos configurados en API Gateway](./imagenes/dsn-gateway.png)

---

## 5. Código Fuente de la Función Lambda

A continuación se presenta el código fuente completo en Python cargado en la función Lambda:

```python
import json
import os
import boto3
from decimal import Decimal
from botocore.exceptions import ClientError

# Inicializar el recurso de DynamoDB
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
    
    # Obtener el método HTTP y el ID de estudiante si está en los parámetros de ruta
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
    # Primero verificamos si el estudiante existe para retornar un error apropiado
    response_check = table.get_item(Key={'id': student_id})
    if 'Item' not in response_check:
        return build_response(404, {"mensaje": "No se encontró el estudiante solicitado para eliminar"})
        
    table.delete_item(Key={'id': student_id})
    
    return build_response(200, {
        "mensaje": "Estudiante eliminado correctamente",
        "id": student_id
    })
```

---

## 6. Pruebas de los Endpoints y Evidencias de Ejecución

Se realizaron las solicitudes a los endpoints HTTP REST expuestos en API Gateway a través de Postman, validando el comportamiento esperado y obteniendo las siguientes evidencias:

### 6.1 Prueba 1: Registrar Estudiante (POST `/estudiantes`)
Se registró con éxito un nuevo estudiante de prueba enviando el payload JSON. El servidor respondió con un código de estado `201 Created` y el cuerpo JSON indicando el registro correcto.

*Evidencia de registro de estudiante (POST):*
![Prueba POST: Registro de Estudiante](./imagenes/postman/dsn-postman-1.png)

---

### 6.2 Prueba 2: Listar Estudiantes (GET `/estudiantes`)
Se consultó el endpoint general para listar los inscritos. La API devolvió un array JSON que contiene el estudiante registrado previamente con código `200 OK`.

*Evidencia de listado de estudiantes (GET):*
![Prueba GET: Listar Estudiantes](./imagenes/postman/dsn-postman-2.png)

---

### 6.3 Prueba 3: Consultar Estudiante por ID (GET `/estudiantes/{id}`)
Se ejecutó la consulta por ID mandando el parámetro de ruta `/estudiantes/E001`. El sistema devolvió la información exacta del estudiante registrado con código `200 OK`.

*Evidencia de consulta de estudiante por ID (GET):*
![Prueba GET: Consultar Estudiante por ID](./imagenes/postman/dsn-postman-3.png)

---

### 6.4 Prueba 4: Eliminar Estudiante por ID (DELETE `/estudiantes/{id}`)
Se envió una solicitud de eliminación del registro mediante el ID. El servidor respondió exitosamente con código `200 OK` confirmando la eliminación.

*Evidencia de eliminación de estudiante por ID (DELETE):*
![Prueba DELETE: Eliminar Estudiante](./imagenes/postman/dsn-postman-4.png)

---

### 6.5 Evidencia de Monitoreo (Amazon CloudWatch Logs)
Se comprobó que las ejecuciones de la función Lambda se registraron con éxito dentro del servicio de logs de CloudWatch. El log stream almacena los JSON recibidos del evento y el flujo detallado de ejecución.

*Evidencia de logs registrados en CloudWatch:*
![Evidencia de logs en CloudWatch](./imagenes/dsn-cloudwatch.png)

---

## 7. Conclusiones

1. Se implementó exitosamente la lógica de negocio mediante AWS Lambda en Python, demostrando la capacidad de ejecutar código backend bajo demanda sin la necesidad de aprovisionar ni administrar infraestructura de servidores.
2. Se configuró Amazon API Gateway empleando la integración Lambda Proxy para estructurar y exponer los endpoints REST de forma pública y escalable, facilitando el enrutamiento de peticiones HTTP en tiempo real.
3. Se configuró el almacenamiento estructurado en Amazon DynamoDB definiendo una clave de partición única (`id`), lo cual aseguró operaciones NoSQL eficientes de lectura, escritura y eliminación de registros de estudiantes.
4. Se aplicaron políticas de seguridad de menor privilegio a través de un rol de ejecución en AWS IAM, logrando restringir y autorizar de forma segura las conexiones directas entre Lambda, DynamoDB y CloudWatch.
5. Se comprobaron y documentaron los resultados de los endpoints de la API mediante pruebas exhaustivas con Postman, validando respuestas correctas para escenarios de registro, listado, consulta y eliminación de datos.
6. Se evidenció que las soluciones sin servidores reducen sustancialmente la complejidad operativa, permiten escalabilidad automática instantánea y optimizan los costos de computación bajo el modelo de pago por uso.

---

## 8. Limpieza de Recursos
Una vez calificado el laboratorio, se procederá a realizar la limpieza de los recursos creados en AWS para evitar cobros futuros:
1.  **API Gateway:** Eliminación de la API REST `RegistroEstudiantesAPI`.
2.  **AWS Lambda:** Eliminación de la función `registro-estudiantes-function`.
3.  **Amazon DynamoDB:** Eliminación de la tabla `EstudiantesEvento`.
4.  **AWS IAM:** Eliminación del rol `LambdaDynamoDBCrudRole` y sus políticas asociadas.
