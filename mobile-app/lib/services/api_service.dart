import 'dart:convert';
import 'dart:io';
import 'package:http/http.dart' as http;

class ApiService {
  // 10.0.2.2 points to host localhost in Android Emulator.
  // Change to '127.0.0.1' or your PC's local IP (e.g., '192.168.1.X') for iOS simulator or physical devices.
  static String baseUrl = 'http://10.0.2.2:8000';

  /// Performs multipart image upload to predict the crop disease.
  /// Returns a map containing the diagnosis, confidence, and treatment recommendations.
  static Future<Map<String, dynamic>> predictCropDisease(File imageFile, {int? userId}) async {
    final uri = Uri.parse('$baseUrl/api/v1/predict${userId != null ? '?user_id=$userId' : ''}');
    
    // Create multipart request
    final request = http.MultipartRequest('POST', uri);
    
    // Attach the file
    request.files.add(
      await http.MultipartFile.fromPath(
        'file', 
        imageFile.path,
      ),
    );
    
    try {
      final streamedResponse = await request.send();
      final response = await http.Response.fromStream(streamedResponse);
      
      if (response.statusCode == 200) {
        return jsonDecode(response.body);
      } else {
        final errorMsg = jsonDecode(response.body)['detail'] ?? 'Failed to analyze image';
        throw Exception('Server Error (${response.statusCode}): $errorMsg');
      }
    } catch (e) {
      throw Exception('Connection failed: $e');
    }
  }

  /// Retrieves the scan history log from the backend.
  static Future<List<dynamic>> getScanHistory({int? userId, int limit = 20}) async {
    final queryParams = <String, String>{
      'limit': limit.toString(),
      if (userId != null) 'user_id': userId.toString(),
    };
    
    final uri = Uri.parse('$baseUrl/api/v1/history').replace(queryParameters: queryParams);
    
    try {
      final response = await http.get(uri);
      
      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        if (data['status'] == 'success') {
          return data['history'] ?? [];
        }
        return [];
      } else {
        throw Exception('Failed to fetch history: Server returned ${response.statusCode}');
      }
    } catch (e) {
      throw Exception('Connection failed: $e');
    }
  }
}
