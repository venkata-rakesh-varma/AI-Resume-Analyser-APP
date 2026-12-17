import 'package:flutter/foundation.dart';

import '../models/job_models.dart';
import '../models/learning_models.dart';
import '../models/resume_models.dart';
import '../services/job_service.dart';

class JobProvider extends ChangeNotifier {
  JobProvider(this._service);

  final JobService _service;

  List<JobModel> _allJobs = const [];
  List<JobRecommendationModel> _recommendations = const [];
  List<JobModel> _savedJobs = const [];
  SkillGapReportModel? _skillGapReport;
  bool _isLoading = false;
  String? _error;

  List<JobModel> get allJobs => _allJobs;
  List<JobRecommendationModel> get recommendations => _recommendations;
  List<JobModel> get savedJobs => _savedJobs;
  SkillGapReportModel? get skillGapReport => _skillGapReport;
  bool get isLoading => _isLoading;
  String? get error => _error;

  bool isJobSaved(int jobId) => _savedJobs.any((j) => j.id == jobId);

  Future<void> loadJobs() async {
    _isLoading = true;
    _error = null;
    notifyListeners();
    try {
      _allJobs = await _service.listJobs();
    } catch (e) {
      _error = e.toString();
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<void> loadRecommendations({
    required ResumeProfileModel profile,
    String? resumeText,
    String? preferredLocation,
    String? preferredExperienceLevel,
    double? yearsOfExperience,
  }) async {
    _isLoading = true;
    _error = null;
    notifyListeners();
    try {
      _recommendations = await _service.recommendJobs(
        profile: profile,
        resumeText: resumeText,
        preferredLocation: preferredLocation,
        preferredExperienceLevel: preferredExperienceLevel,
        yearsOfExperience: yearsOfExperience,
      );
    } catch (e) {
      _error = e.toString();
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<void> loadSkillGaps({
    required ResumeProfileModel profile,
    List<int>? jobIds,
    int topN = 5,
  }) async {
    _isLoading = true;
    _error = null;
    notifyListeners();
    try {
      _skillGapReport = await _service.analyzeSkillGap(
        profile: profile,
        jobIds: jobIds,
        topN: topN,
      );
    } catch (e) {
      _error = e.toString();
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<void> loadSavedJobs() async {
    try {
      _savedJobs = await _service.getSavedJobs();
      notifyListeners();
    } catch (_) {}
  }

  Future<void> toggleSaveJob(int jobId) async {
    try {
      if (isJobSaved(jobId)) {
        await _service.unsaveJob(jobId);
        _savedJobs = _savedJobs.where((j) => j.id != jobId).toList();
      } else {
        await _service.saveJob(jobId);
        await loadSavedJobs();
      }
      notifyListeners();
    } catch (e) {
      _error = e.toString();
      notifyListeners();
    }
  }
}
