import 'package:flutter/foundation.dart';

import '../models/dashboard_models.dart';
import '../services/dashboard_service.dart';

class DashboardProvider extends ChangeNotifier {
  DashboardProvider(this._service);

  final DashboardService _service;

  DashboardAnalyticsModel? _analytics;
  bool _isLoading = false;
  String? _error;

  DashboardAnalyticsModel? get analytics => _analytics;
  bool get isLoading => _isLoading;
  String? get error => _error;

  Future<void> loadAnalytics() async {
    _isLoading = true;
    _error = null;
    notifyListeners();
    try {
      _analytics = await _service.getAnalytics();
    } catch (e) {
      _error = e.toString();
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }
}
