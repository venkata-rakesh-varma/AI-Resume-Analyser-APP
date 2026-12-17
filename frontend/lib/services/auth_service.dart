import '../models/auth_models.dart';
import 'api_client.dart';

class AuthService {
  AuthService(this._client);

  final ApiClient _client;

  Future<AuthResult> register({
    required String email,
    required String fullName,
    required String password,
    String? preferredLocation,
    String? experienceLevel,
    double? yearsOfExperience,
  }) async {
    final data = await _client.post(
      '/auth/register',
      auth: false,
      body: {
        'email': email,
        'full_name': fullName,
        'password': password,
        'preferred_location': preferredLocation,
        'experience_level': experienceLevel,
        'years_of_experience': yearsOfExperience,
      },
    ) as Map<String, dynamic>;
    final result = AuthResult.fromJson(data);
    await _client.tokenStore.saveTokens(
      accessToken: result.accessToken,
      refreshToken: result.refreshToken,
    );
    return result;
  }

  Future<AuthResult> login({
    required String email,
    required String password,
  }) async {
    final data = await _client.post(
      '/auth/login',
      auth: false,
      body: {'email': email, 'password': password},
    ) as Map<String, dynamic>;
    final result = AuthResult.fromJson(data);
    await _client.tokenStore.saveTokens(
      accessToken: result.accessToken,
      refreshToken: result.refreshToken,
    );
    return result;
  }

  Future<UserProfile> getMe() async {
    final data = await _client.get('/auth/me') as Map<String, dynamic>;
    return UserProfile.fromJson(data);
  }

  Future<UserProfile> updateProfile({
    String? fullName,
    String? preferredLocation,
    String? experienceLevel,
    double? yearsOfExperience,
  }) async {
    final data = await _client.put(
      '/auth/me',
      body: {
        'full_name': fullName,
        'preferred_location': preferredLocation,
        'experience_level': experienceLevel,
        'years_of_experience': yearsOfExperience,
      },
    ) as Map<String, dynamic>;
    return UserProfile.fromJson(data);
  }

  Future<void> logout() async {
    try {
      final refreshToken = await _client.tokenStore.getRefreshToken();
      await _client.post(
        '/auth/logout',
        body: {'refresh_token': refreshToken},
      );
    } catch (_) {
      // Clear local tokens even if server revocation fails
    } finally {
      await _client.tokenStore.clearTokens();
    }
  }
}
