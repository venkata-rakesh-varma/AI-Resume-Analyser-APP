import 'package:flutter/foundation.dart';

import '../models/learning_models.dart';
import '../models/resume_models.dart';
import '../services/learning_service.dart';

class LearningProvider extends ChangeNotifier {
  LearningProvider(this._service);

  final LearningService _service;

  List<LearningResourceModel> _resources = const [];
  List<LearningResourceModel> _recommendedResources = const [];
  List<LearningProgressModel> _progressList = const [];
  final List<ChatMessageModel> _chatMessages = [];
  String? _roadmapText;
  List<SourceRefModel> _roadmapSources = const [];
  bool _isLoading = false;
  bool _isChatting = false;
  String? _error;

  List<LearningResourceModel> get resources => _resources;
  List<LearningResourceModel> get recommendedResources => _recommendedResources;
  List<LearningProgressModel> get progressList => _progressList;
  List<ChatMessageModel> get chatMessages => List.unmodifiable(_chatMessages);
  String? get roadmapText => _roadmapText;
  List<SourceRefModel> get roadmapSources => _roadmapSources;
  bool get isLoading => _isLoading;
  bool get isChatting => _isChatting;
  String? get error => _error;

  Future<void> loadResources({String? skill}) async {
    _isLoading = true;
    _error = null;
    notifyListeners();
    try {
      _resources = await _service.getResources(skill: skill);
    } catch (e) {
      _error = e.toString();
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<void> loadRecommended({
    List<String>? skills,
    ResumeProfileModel? profile,
  }) async {
    _isLoading = true;
    _error = null;
    notifyListeners();
    try {
      _recommendedResources = await _service.recommendResources(
        skills: skills,
        profile: profile,
      );
    } catch (e) {
      _error = e.toString();
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<void> sendChatMessage(String query, {String? skillFilter}) async {
    final trimmed = query.trim();
    if (trimmed.isEmpty) return;

    _chatMessages.add(ChatMessageModel(role: 'user', content: trimmed));
    _isChatting = true;
    _error = null;
    notifyListeners();

    try {
      final reply = await _service.chat(
        query: trimmed,
        history: _chatMessages.where((m) => m.role != 'assistant' || m.content.isNotEmpty).toList(),
        skillFilter: skillFilter,
      );
      _chatMessages.add(reply);
    } catch (e) {
      _error = e.toString();
      _chatMessages.add(
        ChatMessageModel(
          role: 'assistant',
          content: 'Error: ${e.toString()}',
          grounded: false,
        ),
      );
    } finally {
      _isChatting = false;
      notifyListeners();
    }
  }

  Future<void> generateRoadmap({
    required String skill,
    int days = 30,
    String level = 'beginner',
  }) async {
    _isLoading = true;
    _error = null;
    notifyListeners();
    try {
      final res = await _service.getRoadmap(skill: skill, days: days, level: level);
      _roadmapText = res.roadmap;
      _roadmapSources = res.sources;
    } catch (e) {
      _error = e.toString();
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<void> loadProgress() async {
    try {
      _progressList = await _service.getProgress();
      notifyListeners();
    } catch (_) {}
  }

  Future<void> updateProgress({
    required String skillName,
    int? resourceId,
    required String status,
    required double progressPercent,
  }) async {
    try {
      await _service.upsertProgress(
        skillName: skillName,
        resourceId: resourceId,
        status: status,
        progressPercent: progressPercent,
      );
      await loadProgress();
    } catch (e) {
      _error = e.toString();
      notifyListeners();
    }
  }
}
