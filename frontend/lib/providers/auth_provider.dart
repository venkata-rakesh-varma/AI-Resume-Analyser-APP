import 'package:flutter/foundation.dart';

import '../core/token_storage.dart';
import '../models/auth_models.dart';
import '../services/auth_service.dart';

class AuthProvider extends ChangeNotifier {
  AuthProvider({
    required this.authService,
    required this.tokenStore,
  });

  final AuthService authService;
  final TokenStore tokenStore;

  UserProfile? _user;
  bool _isLoading = false;
  bool _initialized = false;
  String? _error;

  UserProfile? get user => _user;
  bool get isLoading => _isLoading;
  bool get initialized => _initialized;
  bool get isAuthenticated => _user != null;
  String? get error => _error;

  Future<bool> checkSession() async {
    _isLoading = true;
    notifyListeners();
    try {
      final token = await tokenStore.getAccessToken();
      if (token == null || token.isEmpty) {
        _user = null;
        return false;
      }
      _user = await authService.getMe();
      _error = null;
      return true;
    } catch (_) {
      _user = null;
      await tokenStore.clearTokens();
      return false;
    } finally {
      _isLoading = false;
      _initialized = true;
      notifyListeners();
    }
  }

  Future<bool> login({required String email, required String password}) async {
    _isLoading = true;
    _error = null;
    notifyListeners();
    try {
      final res = await authService.login(email: email, password: password);
      _user = res.user;
      return true;
    } catch (e) {
      _error = e.toString();
      return false;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<bool> register({
    required String email,
    required String fullName,
    required String password,
    String? preferredLocation,
    String? experienceLevel,
    double? yearsOfExperience,
  }) async {
    _isLoading = true;
    _error = null;
    notifyListeners();
    try {
      final res = await authService.register(
        email: email,
        fullName: fullName,
        password: password,
        preferredLocation: preferredLocation,
        experienceLevel: experienceLevel,
        yearsOfExperience: yearsOfExperience,
      );
      _user = res.user;
      return true;
    } catch (e) {
      _error = e.toString();
      return false;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<bool> updateProfile({
    String? fullName,
    String? preferredLocation,
    String? experienceLevel,
    double? yearsOfExperience,
  }) async {
    _isLoading = true;
    _error = null;
    notifyListeners();
    try {
      _user = await authService.updateProfile(
        fullName: fullName,
        preferredLocation: preferredLocation,
        experienceLevel: experienceLevel,
        yearsOfExperience: yearsOfExperience,
      );
      return true;
    } catch (e) {
      _error = e.toString();
      return false;
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<void> logout() async {
    await authService.logout();
    _user = null;
    _error = null;
    notifyListeners();
  }

  void clearError() {
    _error = null;
    notifyListeners();
  }
}
