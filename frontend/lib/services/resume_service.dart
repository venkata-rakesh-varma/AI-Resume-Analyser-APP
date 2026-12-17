import 'dart:typed_data';

import '../models/resume_models.dart';
import 'api_client.dart';

class ResumeService {
  ResumeService(this._client);

  final ApiClient _client;

  Future<ResumeUploadResult> uploadResume({
    required Uint8List bytes,
    required String filename,
  }) async {
    final data = await _client.uploadBytes(
      '/resume/upload',
      bytes: bytes,
      filename: filename,
    ) as Map<String, dynamic>;
    return ResumeUploadResult.fromJson(data);
  }

  Future<({int? resumeId, double? atsScore, ResumeProfileModel profile})> analyzeResume({
    required String resumeText,
    String? filename,
    String? fileHash,
  }) async {
    final data = await _client.post(
      '/resume/analyze',
      body: {
        'resume_text': resumeText,
        'filename': filename,
        'file_hash': fileHash,
        'save': true,
      },
    ) as Map<String, dynamic>;
    return (
      resumeId: (data['resume_id'] as num?)?.toInt(),
      atsScore: (data['ats_score'] as num?)?.toDouble(),
      profile: ResumeProfileModel.fromJson(data['profile'] as Map<String, dynamic>),
    );
  }

  Future<List<ResumeHistoryItem>> getHistory() async {
    final data = await _client.get('/resume/history') as Map<String, dynamic>;
    final list = (data['resumes'] as List?) ?? const [];
    return list
        .map((e) => ResumeHistoryItem.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  Future<ResumeHistoryItem> getById(int id) async {
    final data = await _client.get('/resume/$id') as Map<String, dynamic>;
    return ResumeHistoryItem.fromJson(data);
  }

  Future<void> deleteById(int id) async {
    await _client.delete('/resume/$id');
  }

  Future<AtsScoreModel> checkAtsScore({
    required String resumeText,
    ResumeProfileModel? profile,
    int? jobId,
    String? jobDescription,
  }) async {
    final data = await _client.post(
      '/resume/ats-score',
      body: {
        'resume_text': resumeText,
        if (profile != null) 'profile': profile.toJson(),
        'job_id': ?jobId,
        if (jobDescription != null && jobDescription.isNotEmpty)
          'job_description': jobDescription,
      },
    ) as Map<String, dynamic>;
    return AtsScoreModel.fromJson(data);
  }

  Future<ResumeImproveModel> improveResume({
    required String resumeText,
    ResumeProfileModel? profile,
    int? jobId,
    String? jobDescription,
  }) async {
    final data = await _client.post(
      '/resume/improve',
      body: {
        'resume_text': resumeText,
        if (profile != null) 'profile': profile.toJson(),
        'job_id': ?jobId,
        if (jobDescription != null && jobDescription.isNotEmpty)
          'job_description': jobDescription,
      },
    ) as Map<String, dynamic>;
    return ResumeImproveModel.fromJson(data);
  }
}
