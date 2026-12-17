import '../models/job_models.dart';
import '../models/learning_models.dart';
import '../models/resume_models.dart';
import 'api_client.dart';

class JobService {
  JobService(this._client);

  final ApiClient _client;

  Future<List<JobModel>> listJobs() async {
    final data = await _client.get('/jobs/', auth: false) as List<dynamic>;
    return data
        .map((e) => JobModel.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<JobModel> getJob(int jobId) async {
    final data = await _client.get('/jobs/$jobId', auth: false) as Map<String, dynamic>;
    return JobModel.fromJson(data);
  }

  Future<List<JobRecommendationModel>> recommendJobs({
    required ResumeProfileModel profile,
    String? resumeText,
    String? preferredLocation,
    String? preferredExperienceLevel,
    double? yearsOfExperience,
    int? topN,
  }) async {
    final data = await _client.post(
      '/jobs/recommend',
      auth: false,
      body: {
        'profile': profile.toJson(),
        'resume_text': ?resumeText,
        if (preferredLocation != null && preferredLocation.isNotEmpty)
          'preferred_location': preferredLocation,
        if (preferredExperienceLevel != null && preferredExperienceLevel.isNotEmpty)
          'preferred_experience_level': preferredExperienceLevel,
        'years_of_experience': ?yearsOfExperience,
        'top_n': ?topN,
      },
    ) as Map<String, dynamic>;
    final list = (data['recommendations'] as List?) ?? const [];
    return list
        .map((e) => JobRecommendationModel.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<SkillGapReportModel> analyzeSkillGap({
    required ResumeProfileModel profile,
    List<int>? jobIds,
    int topN = 5,
  }) async {
    final data = await _client.post(
      '/jobs/skill-gap',
      auth: false,
      body: {
        'profile': profile.toJson(),
        'job_ids': ?jobIds,
        'top_n': topN,
      },
    ) as Map<String, dynamic>;
    return SkillGapReportModel.fromJson(data);
  }

  Future<List<JobModel>> getSavedJobs() async {
    final data = await _client.get('/jobs/saved') as List<dynamic>;
    return data
        .map((e) => JobModel.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<void> saveJob(int jobId, {String? notes}) async {
    await _client.post('/jobs/saved', body: {'job_id': jobId, 'notes': notes});
  }

  Future<void> unsaveJob(int jobId) async {
    await _client.delete('/jobs/saved/$jobId');
  }
}
