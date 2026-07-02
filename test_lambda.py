import sys
import json
import unittest
from unittest.mock import MagicMock

# Definir una excepción mockeada para ClientError de botocore
class MockClientError(Exception):
    def __init__(self, error_response, operation_name):
        self.response = error_response
        self.operation_name = operation_name
        super().__init__(f"An error occurred ({error_response['Error']['Code']}) when calling the {operation_name} operation: {error_response['Error']['Message']}")

# Mockear boto3 y botocore antes de importar lambda_function para evitar errores por falta de paquetes locales
mock_boto3 = MagicMock()
mock_botocore_exceptions = MagicMock()
mock_botocore_exceptions.ClientError = MockClientError

sys.modules['boto3'] = mock_boto3
sys.modules['botocore'] = MagicMock()
sys.modules['botocore.exceptions'] = mock_botocore_exceptions

# Importar el handler de la lambda ahora que los módulos de AWS están mockeados
import lambda_function

# Mock de la base de datos en memoria
class MockDynamoDBTable:
    def __init__(self):
        self.db = {}

    def put_item(self, Item):
        self.db[Item['id']] = Item
        return {"ResponseMetadata": {"HTTPStatusCode": 200}}

    def scan(self, ExclusiveStartKey=None):
        return {
            "Items": list(self.db.values()),
            "ResponseMetadata": {"HTTPStatusCode": 200}
        }

    def get_item(self, Key):
        item_id = Key.get('id')
        item = self.db.get(item_id)
        if item:
            return {"Item": dict(item), "ResponseMetadata": {"HTTPStatusCode": 200}}
        return {"ResponseMetadata": {"HTTPStatusCode": 200}}

    def delete_item(self, Key):
        item_id = Key.get('id')
        if item_id in self.db:
            del self.db[item_id]
        return {"ResponseMetadata": {"HTTPStatusCode": 200}}

class TestLambdaHandler(unittest.TestCase):
    def setUp(self):
        # Sustituir la tabla global de la lambda con nuestro mock en memoria
        self.mock_table = MockDynamoDBTable()
        lambda_function.table = self.mock_table
        
        # Estudiante de prueba
        self.estudiante_test = {
            "id": "E001",
            "nombres": "Luis Ángel",
            "apellidos": "Campos Valenzuela",
            "correo": "luis.campos@tecsup.edu.pe",
            "carrera": "Diseño y Desarrollo de Software",
            "ciclo": "5",
            "fechaRegistro": "2026-06-30"
        }

    def test_registrar_estudiante_exito(self):
        event = {
            "httpMethod": "POST",
            "body": json.dumps(self.estudiante_test)
        }
        response = lambda_function.lambda_handler(event, None)
        self.assertEqual(response["statusCode"], 201)
        
        body = json.loads(response["body"])
        self.assertEqual(body["mensaje"], "Estudiante registrado correctamente")
        self.assertEqual(body["id"], "E001")
        
        # Verificar que se guardó en el mock
        self.assertIn("E001", self.mock_table.db)
        self.assertEqual(self.mock_table.db["E001"]["nombres"], "Luis Ángel")

    def test_registrar_estudiante_campos_faltantes(self):
        # Falta "carrera" y "correo"
        incompleto = {
            "id": "E002",
            "nombres": "Ana",
            "apellidos": "Perez",
            "ciclo": "4",
            "fechaRegistro": "2026-07-01"
        }
        event = {
            "httpMethod": "POST",
            "body": json.dumps(incompleto)
        }
        response = lambda_function.lambda_handler(event, None)
        self.assertEqual(response["statusCode"], 400)
        
        body = json.loads(response["body"])
        self.assertEqual(body["mensaje"], "Faltan campos obligatorios en el registro")
        self.assertIn("correo", body["campos_faltantes"])
        self.assertIn("carrera", body["campos_faltantes"])

    def test_listar_estudiantes(self):
        # Insertar algunos registros en el mock directamente
        self.mock_table.put_item(self.estudiante_test)
        self.mock_table.put_item({**self.estudiante_test, "id": "E002", "nombres": "Ana"})
        
        event = {
            "httpMethod": "GET",
            "pathParameters": None
        }
        response = lambda_function.lambda_handler(event, None)
        self.assertEqual(response["statusCode"], 200)
        
        items = json.loads(response["body"])
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["id"], "E001")
        self.assertEqual(items[1]["id"], "E002")

    def test_consultar_estudiante_exito(self):
        # Insertar estudiante
        self.mock_table.put_item(self.estudiante_test)
        
        event = {
            "httpMethod": "GET",
            "pathParameters": {"id": "E001"}
        }
        response = lambda_function.lambda_handler(event, None)
        self.assertEqual(response["statusCode"], 200)
        
        body = json.loads(response["body"])
        self.assertEqual(body["id"], "E001")
        self.assertEqual(body["nombres"], "Luis Ángel")

    def test_consultar_estudiante_no_encontrado(self):
        event = {
            "httpMethod": "GET",
            "pathParameters": {"id": "E999"}
        }
        response = lambda_function.lambda_handler(event, None)
        self.assertEqual(response["statusCode"], 404)
        
        body = json.loads(response["body"])
        self.assertEqual(body["mensaje"], "No se encontró el estudiante solicitado")

    def test_eliminar_estudiante_exito(self):
        # Insertar estudiante
        self.mock_table.put_item(self.estudiante_test)
        
        event = {
            "httpMethod": "DELETE",
            "pathParameters": {"id": "E001"}
        }
        response = lambda_function.lambda_handler(event, None)
        self.assertEqual(response["statusCode"], 200)
        
        body = json.loads(response["body"])
        self.assertEqual(body["mensaje"], "Estudiante eliminado correctamente")
        self.assertEqual(body["id"], "E001")
        
        # Verificar que ya no está en el mock
        self.assertNotIn("E001", self.mock_table.db)

    def test_eliminar_estudiante_no_encontrado(self):
        event = {
            "httpMethod": "DELETE",
            "pathParameters": {"id": "E999"}
        }
        response = lambda_function.lambda_handler(event, None)
        self.assertEqual(response["statusCode"], 404)
        
        body = json.loads(response["body"])
        self.assertEqual(body["mensaje"], "No se encontró el estudiante solicitado para eliminar")

if __name__ == '__main__':
    unittest.main()
