import http.server
import socketserver
import json
import urllib.parse
from http import HTTPStatus
import os
import mimetypes
from services import AuthService, TransactionService, AnalysisService

# Initialize Services
auth_service = AuthService()
transaction_service = TransactionService()
analysis_service = AnalysisService()

class RequestHandler(http.server.BaseHTTPRequestHandler):
    STATIC_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'frontend'))

    def do_GET(self):
        parsed_path = urllib.parse.urlparse(self.path)
        path = parsed_path.path
        query = urllib.parse.parse_qs(parsed_path.query)

        if path.startswith('/api/'):
            self.handle_api_get(path, query)
        else:
            self.handle_static(path)

    def do_POST(self):
        parsed_path = urllib.parse.urlparse(self.path)
        path = parsed_path.path

        if path.startswith('/api/'):
            content_length = int(self.headers.get('Content-Length', 0))
            body_data = self.rfile.read(content_length)
            try:
                body = json.loads(body_data) if body_data else {}
            except json.JSONDecodeError:
                self.send_error_response(HTTPStatus.BAD_REQUEST, "Invalid JSON")
                return

            self.handle_api_post(path, body)
        else:
            self.send_error_response(HTTPStatus.METHOD_NOT_ALLOWED, "Method not allowed")

    def handle_static(self, path):
        if path == '/':
            path = '/index.html'
        
        # Sanitize path to prevent directory traversal
        path = path.lstrip('/')
        full_path = os.path.abspath(os.path.join(self.STATIC_DIR, path))
        
        if not full_path.startswith(self.STATIC_DIR) or not os.path.exists(full_path) or not os.path.isfile(full_path):
            self.send_error_response(HTTPStatus.NOT_FOUND, "File not found")
            return

        mime_type, _ = mimetypes.guess_type(full_path)
        if not mime_type:
            mime_type = 'application/octet-stream'

        try:
            with open(full_path, 'rb') as f:
                content = f.read()
            self.send_response(HTTPStatus.OK)
            self.send_header('Content-type', mime_type)
            self.end_headers()
            self.wfile.write(content)
        except Exception as e:
            self.send_error_response(HTTPStatus.INTERNAL_SERVER_ERROR, str(e))

    def handle_api_get(self, path, query):
        try:
            user = self.get_current_user()
            
            if path == '/api/user':
                if not user:
                    self.send_json_response({'error': 'Not authenticated'}, status=HTTPStatus.UNAUTHORIZED)
                    return
                self.send_json_response({'id': user.id, 'username': user.username})

            elif path == '/api/businesses':
                if not user:
                    return self.send_unauthorized()
                businesses = transaction_service.get_businesses(user.id)
                self.send_json_response(businesses)

            elif path == '/api/categories':
                if not user:
                    return self.send_unauthorized()
                categories = transaction_service.get_categories()
                self.send_json_response(categories)

            elif path == '/api/transactions':
                if not user:
                    return self.send_unauthorized()
                b_id = query.get('business_id', [None])[0]
                if not b_id:
                    return self.send_error_response(HTTPStatus.BAD_REQUEST, "Missing business_id")
                transactions = transaction_service.get_transactions(b_id)
                self.send_json_response(transactions)

            elif path == '/api/analysis/summary':
                if not user:
                    return self.send_unauthorized()
                b_id = query.get('business_id', [None])[0]
                if not b_id:
                    return self.send_error_response(HTTPStatus.BAD_REQUEST, "Missing business_id")
                summary = analysis_service.get_financial_summary(b_id)
                self.send_json_response(summary)

            elif path == '/api/analysis/breakdown':
                if not user:
                    return self.send_unauthorized()
                b_id = query.get('business_id', [None])[0]
                breakdown = analysis_service.get_expense_breakdown(b_id)
                self.send_json_response(breakdown)
            
            elif path == '/api/analysis/forecast':
                if not user:
                    return self.send_unauthorized()
                b_id = query.get('business_id', [None])[0]
                days = int(query.get('days', [30])[0])
                forecast = analysis_service.get_cash_flow_forecast(b_id, days)
                self.send_json_response(forecast)

            elif path == '/api/analysis/anomalies':
                if not user:
                    return self.send_unauthorized()
                b_id = query.get('business_id', [None])[0]
                anomalies = analysis_service.detect_anomalies(b_id)
                self.send_json_response(anomalies)
            
            elif path == '/api/export':
                # Allow token in query param for file download
                if not user:
                    token = query.get('token', [None])[0]
                    if token:
                        user = auth_service.get_user_from_session(token)
                
                if not user:
                    return self.send_unauthorized()
                b_id = query.get('business_id', [None])[0]
                csv_data = analysis_service.generate_csv_report(b_id)
                self.send_response(HTTPStatus.OK)
                self.send_header('Content-Type', 'text/csv')
                self.send_header('Content-Disposition', 'attachment; filename="report.csv"')
                self.end_headers()
                self.wfile.write(csv_data.encode('utf-8'))

            else:
                self.send_error_response(HTTPStatus.NOT_FOUND, "API Endpoint not found")

        except Exception as e:
            self.send_error_response(HTTPStatus.INTERNAL_SERVER_ERROR, f"Server Error: {str(e)}")

    def handle_api_post(self, path, body):
        try:
            if path == '/api/register':
                username = body.get('username')
                password = body.get('password')
                if not username or not password:
                    return self.send_error_response(HTTPStatus.BAD_REQUEST, "Missing fields")
                success = auth_service.register(username, password)
                if success:
                    self.send_json_response({'message': 'Registered successfully'})
                else:
                    self.send_error_response(HTTPStatus.BAD_REQUEST, "Registration failed")

            elif path == '/api/login':
                username = body.get('username')
                password = body.get('password')
                token = auth_service.login(username, password)
                if token:
                    self.send_json_response({'token': token})
                else:
                    self.send_error_response(HTTPStatus.UNAUTHORIZED, "Invalid credentials")

            elif path == '/api/logout':
                token = self.headers.get('Authorization', '').replace('Bearer ', '')
                if token:
                    auth_service.logout(token)
                self.send_json_response({'message': 'Logged out'})

            elif path == '/api/businesses':
                user = self.get_current_user()
                if not user:
                    return self.send_unauthorized()
                name = body.get('name')
                currency = body.get('currency', 'USD')
                if not name:
                    return self.send_error_response(HTTPStatus.BAD_REQUEST, "Missing name")
                b_id = transaction_service.create_business(user.id, name, currency)
                self.send_json_response({'id': b_id, 'message': 'Business created'})

            elif path == '/api/transactions':
                user = self.get_current_user()
                if not user:
                    return self.send_unauthorized()
                
                required = ['business_id', 'amount', 'date', 'type']
                if not all(k in body for k in required):
                    return self.send_error_response(HTTPStatus.BAD_REQUEST, "Missing fields")
                
                t_id = transaction_service.add_transaction(
                    body['business_id'], body['amount'], body['date'],
                    body.get('description', ''), body['type'], body.get('category_id')
                )
                self.send_json_response({'id': t_id, 'message': 'Transaction added'})

            else:
                self.send_error_response(HTTPStatus.NOT_FOUND, "API Endpoint not found")

        except Exception as e:
            self.send_error_response(HTTPStatus.INTERNAL_SERVER_ERROR, f"Server Error: {str(e)}")

    def get_current_user(self):
        auth_header = self.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return None
        token = auth_header.split(' ')[1]
        return auth_service.get_user_from_session(token)

    def send_json_response(self, data, status=HTTPStatus.OK):
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode('utf-8'))

    def send_error_response(self, status, message):
        self.send_json_response({'error': message}, status=status)

    def send_unauthorized(self):
        self.send_error_response(HTTPStatus.UNAUTHORIZED, "Unauthorized")

class ThreadingHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True

if __name__ == '__main__':
    # Ensure static directory exists
    if not os.path.exists(RequestHandler.STATIC_DIR):
        os.makedirs(RequestHandler.STATIC_DIR)
        
    port = int(os.environ.get('PORT', 8000))
    server = ThreadingHTTPServer(('0.0.0.0', port), RequestHandler)
    print(f"Server running at http://localhost:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server...")
        server.server_close()
