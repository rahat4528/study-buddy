import 'dart:convert';
import 'package:http/http.dart' as http;

class ApiClient {
  ApiClient({String? baseUrl})
      : baseUrl = baseUrl ?? const String.fromEnvironment('API_URL', defaultValue: 'http://10.0.2.2:8000');

  final String baseUrl;
  String? accessToken;

  Map<String, String> _headers() => {
        'Content-Type': 'application/json',
        if (accessToken != null) 'Authorization': 'Bearer $accessToken',
      };

  Future<Map<String, dynamic>?> register({
    required String email,
    required String password,
    required String displayName,
    required String language,
    required String educationLevel,
    required String countryCode,
  }) async {
    try {
      final resp = await http
          .post(
            Uri.parse('$baseUrl/api/v1/auth/register'),
            headers: _headers(),
            body: jsonEncode({
              'email': email,
              'password': password,
              'display_name': displayName,
              'self_confirmed_muslim_student': true,
              'language': language,
              'education_level': educationLevel,
              'country_code': countryCode,
              'wellbeing_disclaimer_accepted': true,
            }),
          )
          .timeout(const Duration(seconds: 6));
      if (resp.statusCode == 201) {
        final data = jsonDecode(resp.body) as Map<String, dynamic>;
        accessToken = data['access_token'] as String?;
        return data;
      }
      return null;
    } catch (_) {
      return null; // Graceful offline mode
    }
  }

  Future<Map<String, dynamic>?> login(String email, String password) async {
    try {
      final resp = await http
          .post(
            Uri.parse('$baseUrl/api/v1/auth/login'),
            headers: _headers(),
            body: jsonEncode({'email': email, 'password': password}),
          )
          .timeout(const Duration(seconds: 6));
      if (resp.statusCode == 200) {
        final data = jsonDecode(resp.body) as Map<String, dynamic>;
        accessToken = data['access_token'] as String?;
        return data;
      }
      return null;
    } catch (_) {
      return null;
    }
  }

  Future<List<Map<String, dynamic>>?> fetchHelplines(String countryCode) async {
    try {
      final resp = await http
          .get(Uri.parse('$baseUrl/api/v1/wellbeing/helplines?country_code=$countryCode'))
          .timeout(const Duration(seconds: 5));
      if (resp.statusCode == 200) {
        return (jsonDecode(resp.body) as List<dynamic>).cast<Map<String, dynamic>>();
      }
      return null;
    } catch (_) {
      return null;
    }
  }

  Future<bool> deleteRemoteAccount() async {
    if (accessToken == null) return false;
    try {
      final resp = await http
          .delete(Uri.parse('$baseUrl/api/v1/account'), headers: _headers())
          .timeout(const Duration(seconds: 6));
      if (resp.statusCode == 200) {
        accessToken = null;
        return true;
      }
      return false;
    } catch (_) {
      return false;
    }
  }
}
