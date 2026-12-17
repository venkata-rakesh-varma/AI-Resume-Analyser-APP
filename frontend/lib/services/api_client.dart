import 'dart:convert';
import 'dart:typed_data';

import 'package:http/http.dart' as http;

import '../core/api_config.dart';
import '../core/token_storage.dart';

class ApiException implements Exception {
  final int statusCode;
  final String message;

  const ApiException(this.statusCode, this.message);

  @override
  String toString() => message;
}

class ApiClient {
  ApiClient({
    required this.tokenStore,
    http.Client? httpClient,
    String? baseUrl,
  })  : _http = httpClient ?? http.Client(),
        baseUrl = baseUrl ?? ApiConfig.baseUrl;

  final TokenStore tokenStore;
  final http.Client _http;
  final String baseUrl;

  Uri _uri(String path, [Map<String, String>? query]) {
    final normalized = path.startsWith('/') ? path : '/$path';
    final parsed = Uri.parse('$baseUrl$normalized');
    if (query == null || query.isEmpty) return parsed;
    return parsed.replace(queryParameters: query);
  }

  Future<Map<String, String>> _headers({bool auth = true, bool jsonBody = true}) async {
    final headers = <String, String>{};
    if (jsonBody) {
      headers['Content-Type'] = 'application/json';
    }
    if (auth) {
      final token = await tokenStore.getAccessToken();
      if (token != null && token.isNotEmpty) {
        headers['Authorization'] = 'Bearer $token';
      }
    }
    return headers;
  }

  dynamic _decodeResponse(http.Response response) {
    final bodyText = response.body.trim();
    dynamic decoded;
    if (bodyText.isNotEmpty) {
      try {
        decoded = jsonDecode(bodyText);
      } catch (_) {
        decoded = bodyText;
      }
    }

    if (response.statusCode >= 200 && response.statusCode < 300) {
      return decoded;
    }

    String msg = 'Request failed (${response.statusCode})';
    if (decoded is Map<String, dynamic> && decoded['detail'] != null) {
      msg = decoded['detail'].toString();
    } else if (decoded is String && decoded.isNotEmpty) {
      msg = decoded;
    }
    throw ApiException(response.statusCode, msg);
  }

  Future<bool> _tryRefreshToken() async {
    final refreshToken = await tokenStore.getRefreshToken();
    if (refreshToken == null || refreshToken.isEmpty) {
      return false;
    }

    final response = await _http.post(
      _uri('/auth/refresh'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'refresh_token': refreshToken}),
    );

    if (response.statusCode == 200) {
      final data = jsonDecode(response.body) as Map<String, dynamic>;
      await tokenStore.saveTokens(
        accessToken: data['access_token'] as String,
        refreshToken: data['refresh_token'] as String,
      );
      return true;
    }
    await tokenStore.clearTokens();
    return false;
  }

  Future<dynamic> get(
    String path, {
    Map<String, String>? query,
    bool auth = true,
  }) async {
    var response = await _http.get(
      _uri(path, query),
      headers: await _headers(auth: auth, jsonBody: false),
    );
    if (response.statusCode == 401 && auth && await _tryRefreshToken()) {
      response = await _http.get(
        _uri(path, query),
        headers: await _headers(auth: auth, jsonBody: false),
      );
    }
    return _decodeResponse(response);
  }

  Future<dynamic> post(
    String path, {
    Object? body,
    bool auth = true,
  }) async {
    final encoded = body == null ? null : jsonEncode(body);
    var response = await _http.post(
      _uri(path),
      headers: await _headers(auth: auth),
      body: encoded,
    );
    if (response.statusCode == 401 && auth && await _tryRefreshToken()) {
      response = await _http.post(
        _uri(path),
        headers: await _headers(auth: auth),
        body: encoded,
      );
    }
    return _decodeResponse(response);
  }

  Future<dynamic> put(
    String path, {
    Object? body,
    bool auth = true,
  }) async {
    final encoded = body == null ? null : jsonEncode(body);
    var response = await _http.put(
      _uri(path),
      headers: await _headers(auth: auth),
      body: encoded,
    );
    if (response.statusCode == 401 && auth && await _tryRefreshToken()) {
      response = await _http.put(
        _uri(path),
        headers: await _headers(auth: auth),
        body: encoded,
      );
    }
    return _decodeResponse(response);
  }

  Future<dynamic> delete(String path, {bool auth = true}) async {
    var response = await _http.delete(
      _uri(path),
      headers: await _headers(auth: auth, jsonBody: false),
    );
    if (response.statusCode == 401 && auth && await _tryRefreshToken()) {
      response = await _http.delete(
        _uri(path),
        headers: await _headers(auth: auth, jsonBody: false),
      );
    }
    return _decodeResponse(response);
  }

  Future<dynamic> uploadBytes(
    String path, {
    required Uint8List bytes,
    required String filename,
    String fieldName = 'file',
    bool auth = true,
  }) async {
    Future<http.Response> sendRequest() async {
      final request = http.MultipartRequest('POST', _uri(path));
      request.headers.addAll(await _headers(auth: auth, jsonBody: false));
      request.files.add(
        http.MultipartFile.fromBytes(fieldName, bytes, filename: filename),
      );
      final streamed = await _http.send(request);
      return http.Response.fromStream(streamed);
    }

    var response = await sendRequest();
    if (response.statusCode == 401 && auth && await _tryRefreshToken()) {
      response = await sendRequest();
    }
    return _decodeResponse(response);
  }
}
