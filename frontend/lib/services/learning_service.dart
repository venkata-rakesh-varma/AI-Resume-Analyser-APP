import '../models/learning_models.dart';
import '../models/resume_models.dart';
import 'api_client.dart';

class LearningService {
  LearningService(this._client);

  final ApiClient _client;

  Future<List<LearningResourceModel>> getResources({String? skill}) async {
    final data = await _client.get(
      '/learning/resources',
      auth: false,
      query: skill != null && skill.isNotEmpty ? {'skill': skill} : null,
    ) as List<dynamic>;
    return data
        .map((e) => LearningResourceModel.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<List<LearningResourceModel>> recommendResources({
    List<String>? skills,
    ResumeProfileModel? profile,
  }) async {
    final data = await _client.post(
      '/learning/recommend',
      auth: false,
      body: {
        'skills': skills ?? const [],
        if (profile != null) 'profile': profile.toJson(),
      },
    ) as Map<String, dynamic>;
    final list = (data['recommended_resources'] as List?) ?? const [];
    return list
        .map((e) => LearningResourceModel.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<ChatMessageModel> chat({
    required String query,
    List<ChatMessageModel> history = const [],
    String? skillFilter,
  }) async {
    final data = await _client.post(
      '/learning/chat',
      auth: false,
      body: {
        'query': query,
        'history': history
            .map((h) => {'role': h.role, 'content': h.content})
            .toList(),
        if (skillFilter != null && skillFilter.isNotEmpty)
          'skill_filter': skillFilter,
      },
    ) as Map<String, dynamic>;

    final sources = (data['sources'] as List?)
            ?.map((e) => SourceRefModel.fromJson(e as Map<String, dynamic>))
            .toList() ??
        const <SourceRefModel>[];

    return ChatMessageModel(
      role: 'assistant',
      content: data['answer'] as String? ?? '',
      grounded: data['grounded'] as bool? ?? false,
      sources: sources,
    );
  }

  Future<({String roadmap, bool grounded, List<SourceRefModel> sources})> getRoadmap({
    required String skill,
    int days = 30,
    String level = 'beginner',
  }) async {
    final data = await _client.get(
      '/learning/roadmap',
      auth: false,
      query: {
        'skill': skill,
        'days': days.toString(),
        'level': level,
      },
    ) as Map<String, dynamic>;
    final sources = (data['sources'] as List?)
            ?.map((e) => SourceRefModel.fromJson(e as Map<String, dynamic>))
            .toList() ??
        const <SourceRefModel>[];
    return (
      roadmap: data['roadmap'] as String? ?? '',
      grounded: data['grounded'] as bool? ?? false,
      sources: sources,
    );
  }

  Future<List<LearningProgressModel>> getProgress() async {
    final data = await _client.get('/learning/progress') as List<dynamic>;
    return data
        .map((e) => LearningProgressModel.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<LearningProgressModel> upsertProgress({
    required String skillName,
    int? resourceId,
    required String status,
    required double progressPercent,
    String? notes,
  }) async {
    final data = await _client.post(
      '/learning/progress',
      body: {
        'skill_name': skillName,
        'resource_id': resourceId,
        'status': status,
        'progress_percent': progressPercent,
        'notes': notes,
      },
    ) as Map<String, dynamic>;
    return LearningProgressModel.fromJson(data);
  }

  Future<void> deleteProgress(int id) async {
    await _client.delete('/learning/progress/$id');
  }
}
