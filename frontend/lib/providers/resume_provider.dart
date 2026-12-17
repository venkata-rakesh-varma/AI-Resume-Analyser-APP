import 'package:flutter/foundation.dart';

import '../models/resume_models.dart';
import '../services/resume_service.dart';

class ResumeProvider extends ChangeNotifier {
  ResumeProvider(this._service);

  final ResumeService _service;

  ResumeUploadResult? _lastUpload;
  ResumeProfileModel? _currentProfile;
  String? _currentResumeText;
  double? _currentAtsScore;
  AtsScoreModel? _atsReport;
  ResumeImproveModel? _improveReport;
  List<ResumeHistoryItem> _history = const [];

  bool _isUploading = false;
  bool _isAnalyzing = false;
  bool _isImproving = false;
  bool _isLoadingHistory = false;
  String? _error;

  ResumeUploadResult? get lastUpload => _lastUpload;
  ResumeProfileModel? get currentProfile => _currentProfile;
  String? get currentResumeText => _currentResumeText;
  double? get currentAtsScore => _currentAtsScore;
  AtsScoreModel? get atsReport => _atsReport;
  ResumeImproveModel? get improveReport => _improveReport;
  List<ResumeHistoryItem> get history => _history;

  bool get isUploading => _isUploading;
  bool get isAnalyzing => _isAnalyzing;
  bool get isImproving => _isImproving;
  bool get isLoadingHistory => _isLoadingHistory;
  String? get error => _error;

  Future<bool> uploadAndAnalyze({
    required Uint8List bytes,
    required String filename,
  }) async {
    _isUploading = true;
    _error = null;
    notifyListeners();
    try {
      final uploaded = await _service.uploadResume(bytes: bytes, filename: filename);
      _lastUpload = uploaded;
      _currentResumeText = uploaded.extractedText;
      _isUploading = false;
      _isAnalyzing = true;
      notifyListeners();

      final analyzed = await _service.analyzeResume(
        resumeText: uploaded.extractedText,
        filename: uploaded.filename,
        fileHash: uploaded.fileHash,
      );
      _currentProfile = analyzed.profile;
      _currentAtsScore = analyzed.atsScore;
      _atsReport = null;
      _improveReport = null;
      return true;
    } catch (e) {
      _error = e.toString();
      return false;
    } finally {
      _isUploading = false;
      _isAnalyzing = false;
      notifyListeners();
    }
  }

  Future<bool> analyzePastedText(String text) async {
    _isAnalyzing = true;
    _error = null;
    notifyListeners();
    try {
      _currentResumeText = text;
      final analyzed = await _service.analyzeResume(resumeText: text);
      _currentProfile = analyzed.profile;
      _currentAtsScore = analyzed.atsScore;
      _atsReport = null;
      _improveReport = null;
      return true;
    } catch (e) {
      _error = e.toString();
      return false;
    } finally {
      _isAnalyzing = false;
      notifyListeners();
    }
  }

  Future<void> loadHistory() async {
    _isLoadingHistory = true;
    _error = null;
    notifyListeners();
    try {
      _history = await _service.getHistory();
    } catch (e) {
      _error = e.toString();
    } finally {
      _isLoadingHistory = false;
      notifyListeners();
    }
  }

  Future<bool> selectHistoryItem(int resumeId) async {
    _isLoadingHistory = true;
    _error = null;
    notifyListeners();
    try {
      final item = await _service.getById(resumeId);
      _currentProfile = item.profile;
      _currentResumeText = item.extractedText;
      _currentAtsScore = item.atsScore;
      _atsReport = null;
      _improveReport = null;
      return true;
    } catch (e) {
      _error = e.toString();
      return false;
    } finally {
      _isLoadingHistory = false;
      notifyListeners();
    }
  }

  Future<void> deleteHistoryItem(int resumeId) async {
    try {
      await _service.deleteById(resumeId);
      _history = _history.where((r) => r.id != resumeId).toList();
      notifyListeners();
    } catch (e) {
      _error = e.toString();
      notifyListeners();
    }
  }

  Future<bool> runAtsCheck({int? jobId, String? jobDescription}) async {
    if (_currentResumeText == null || _currentResumeText!.trim().length < 50) {
      _error = 'Upload or analyze a resume first.';
      notifyListeners();
      return false;
    }
    _isImproving = true;
    _error = null;
    notifyListeners();
    try {
      _atsReport = await _service.checkAtsScore(
        resumeText: _currentResumeText!,
        profile: _currentProfile,
        jobId: jobId,
        jobDescription: jobDescription,
      );
      _currentAtsScore = _atsReport?.atsScore;
      return true;
    } catch (e) {
      _error = e.toString();
      return false;
    } finally {
      _isImproving = false;
      notifyListeners();
    }
  }

  Future<bool> runAiImprovement({int? jobId, String? jobDescription}) async {
    if (_currentResumeText == null || _currentResumeText!.trim().length < 50) {
      _error = 'Upload or analyze a resume first.';
      notifyListeners();
      return false;
    }
    _isImproving = true;
    _error = null;
    notifyListeners();
    try {
      _improveReport = await _service.improveResume(
        resumeText: _currentResumeText!,
        profile: _currentProfile,
        jobId: jobId,
        jobDescription: jobDescription,
      );
      _atsReport = _improveReport?.atsReport;
      _currentAtsScore = _improveReport?.overallQualityScore;
      return true;
    } catch (e) {
      _error = e.toString();
      return false;
    } finally {
      _isImproving = false;
      notifyListeners();
    }
  }
}
