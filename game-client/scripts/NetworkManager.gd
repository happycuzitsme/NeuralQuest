extends Node

# NetworkManager manages GET/POST requests to the FastAPI backend.
# You can add this script as an Autoload (Singleton) in Godot settings for global access.

const BASE_URL = "http://localhost:8000"

# Fetch a quiz from the backend based on a query/topic
# callback signature: func(success: bool, response_data: Dictionary)
func request_quiz(query_text: String, callback: Callable) -> void:
	var http_request = HTTPRequest.new()
	add_child(http_request)
	
	# Connect to the callback dynamically using a lambda function
	http_request.request_completed.connect(
		func(result: int, response_code: int, headers: PackedStringArray, body: PackedByteArray):
			var parsed_response = _parse_response(result, response_code, body)
			var success = (response_code == 200) and parsed_response.has("quiz")
			callback.call(success, parsed_response)
			http_request.queue_free()
	)
	
	var headers = ["Content-Type: application/json"]
	var payload = JSON.stringify({ "query": query_text })
	
	var error = http_request.request(BASE_URL + "/quiz", headers, HTTPClient.METHOD_POST, payload)
	if error != OK:
		push_error("NetworkManager: Failed to send /quiz request. Error code: " + str(error))
		callback.call(false, {"error": "Failed to initiate connection"})
		http_request.queue_free()

# Submit student code to the FastAPI secure execution sandbox
# callback signature: func(success: bool, response_data: Dictionary)
func submit_code(code_content: String, test_cases: Array, callback: Callable) -> void:
	var http_request = HTTPRequest.new()
	add_child(http_request)
	
	http_request.request_completed.connect(
		func(result: int, response_code: int, headers: PackedStringArray, body: PackedByteArray):
			var parsed_response = _parse_response(result, response_code, body)
			var success = (response_code == 200)
			callback.call(success, parsed_response)
			http_request.queue_free()
	)
	
	var headers = ["Content-Type: application/json"]
	var payload = JSON.stringify({
		"language": "python",
		"code": code_content,
		"test_cases": test_cases
	})
	
	var error = http_request.request(BASE_URL + "/sandbox/submit", headers, HTTPClient.METHOD_POST, payload)
	if error != OK:
		push_error("NetworkManager: Failed to send /sandbox/submit request. Error code: " + str(error))
		callback.call(false, {"error": "Failed to initiate connection"})
		http_request.queue_free()

# Trigger PDF syllabus ingestion
# callback signature: func(success: bool, response_data: Dictionary)
func trigger_ingestion(callback: Callable) -> void:
	var http_request = HTTPRequest.new()
	add_child(http_request)
	
	http_request.request_completed.connect(
		func(result: int, response_code: int, headers: PackedStringArray, body: PackedByteArray):
			var parsed_response = _parse_response(result, response_code, body)
			var success = (response_code == 200)
			callback.call(success, parsed_response)
			http_request.queue_free()
	)
	
	var error = http_request.request(BASE_URL + "/ingest", [], HTTPClient.METHOD_POST, "")
	if error != OK:
		push_error("NetworkManager: Failed to send /ingest request. Error code: " + str(error))
		callback.call(false, {"error": "Failed to initiate connection"})
		http_request.queue_free()

# Internal helper to parse response bytes to dictionary
func _parse_response(result: int, response_code: int, body: PackedByteArray) -> Dictionary:
	if result != HTTPRequest.RESULT_SUCCESS:
		return {"error": "Network request failed. Connection error."}
		
	var body_string = body.get_string_from_utf8()
	if body_string.is_empty():
		return {"error": "Empty response body."}
		
	var json = JSON.new()
	var error = json.parse(body_string)
	
	if error == OK:
		if typeof(json.data) == TYPE_DICTIONARY:
			return json.data
		else:
			return {"result": json.data}
	else:
		return {"error": "Failed to parse response: " + json.get_error_message()}
