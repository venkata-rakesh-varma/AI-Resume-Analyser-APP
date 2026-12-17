import '../models/dashboard_models.dart';
import 'api_client.dart';

class DashboardService {
  DashboardService(this._client);

  final ApiClient _client;

  Future<DashboardAnalyticsModel> getAnalytics() async {
    final data = await _client.get('/dashboard/analytics') as Map<String, dynamic>;
    return DashboardAnalyticsModel.fromJson(data);
  }
}
