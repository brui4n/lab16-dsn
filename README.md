# Registro Cloud Innovation Day - Solución Serverless en AWS

Este repositorio contiene la solución completa para el laboratorio de despliegue de una aplicación serverless en AWS Lambda, DynamoDB y API Gateway para el registro y consulta de estudiantes.

## Contenido del Repositorio

*   **`lambda_function.py`**: Código fuente de la función Lambda en Python. Maneja el enrutamiento CRUD y la comunicación con DynamoDB.
*   **`test_lambda.py`**: Suite de pruebas locales automatizadas que simula las peticiones de API Gateway y el comportamiento de DynamoDB en memoria.
*   **`Lab16.postman_collection.json`**: Colección exportada de Postman configurada con variables para probar todos los endpoints REST expuestos de la API en AWS.
*   **`INFORME_DRAFT.md`**: Plantilla/borrador del informe final solicitado para la entrega, estructurado con carátula, diagrama de arquitectura en Mermaid, paso a paso detallado y plantillas de evidencias.

---

## Pruebas Locales (Verificación del Código)

Puedes verificar el correcto funcionamiento del enrutamiento de la función Lambda de forma local y sin necesidad de instalar el SDK de AWS (`boto3`) mediante el script de pruebas automatizadas.

Para ejecutar las pruebas:
```bash
python3 test_lambda.py
```

El script validará 7 escenarios de prueba incluyendo registros exitosos, validación de campos obligatorios, listado general, consultas por ID (encontrados y no encontrados) y eliminaciones, reportando los resultados en la consola.

---

## Guía Rápida de Despliegue en AWS

### 1. Tabla DynamoDB
*   Nombre: `EstudiantesEvento`
*   Clave Primaria: `id` (Tipo String)

### 2. Rol de IAM
*   Crear un rol para **Lambda** con las políticas:
    *   `AmazonDynamoDBFullAccess`
    *   `AWSLambdaBasicExecutionRole`

### 3. Función Lambda
*   Crear una función desde cero con nombre `registro-estudiantes-function` usando el runtime **Python 3.12** (o superior).
*   En **Execution role**, asigna el rol creado anteriormente.
*   Pega el contenido de `lambda_function.py` en el editor web y haz clic en **Deploy**.

### 4. API Gateway
*   Crea una **REST API** llamada `RegistroEstudiantesAPI`.
*   Crea los recursos:
    *   `/estudiantes` (Soporta métodos `GET` y `POST`)
    *   `/estudiantes/{id}` (Soporta métodos `GET` y `DELETE`)
*   *Nota*: Asegúrate de marcar la casilla **Lambda proxy integration** (Integración proxy de Lambda) al crear cada uno de los 4 métodos.
*   Habilita CORS en ambos recursos.
*   Despliega la API en una etapa llamada `prod` y copia la URL base generada.

---

## Pruebas en Postman

1.  Abre Postman e importa el archivo `postman_collection.json`.
2.  Haz clic derecho sobre la colección cargada **Registro Cloud Innovation Day** y selecciona **Edit**.
3.  Usa como url base (API): `https://ai0ytovgkh.execute-api.us-east-1.amazonaws.com/prod`.
4.  Ejecuta las peticiones en orden numérico para registrar, listar, consultar por ID y eliminar.
