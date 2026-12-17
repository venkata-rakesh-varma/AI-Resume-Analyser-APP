class DashboardAnalyticsModel {
  final int totalResumesAnalyzed;
  final double averageJobMatchPercentage;
  final double latestAtsScore;
  final double averageLearningProgress;
  final int savedJobsCount;
  final List<Map<String, dynamic>> bestMatchingJobs;
  final List<Map<String, dynamic>> mostCommonMissingSkills;
  final List<Map<String, dynamic>> recentAnalysisHistory;
  final Map<String, int> learningStatusBreakdown;

  const DashboardAnalyticsModel({
    this.totalResumesAnalyzed = 0,
    this.averageJobMatchPercentage = 0.0,
    this.latestAtsScore = 0.0,
    this.averageLearningProgress = 0.0,
    this.savedJobsCount = 0,
    this.bestMatchingJobs = const [],
    this.mostCommonMissingSkills = const [],
    this.recentAnalysisHistory = const [],
    this.learningStatusBreakdown = const {},
  });

  factory DashboardAnalyticsModel.fromJson(Map<String, dynamic> json) {
    final rawBreakdown = (json['learning_status_breakdown'] as Map<String, dynamic>?) ?? const {};
    return DashboardAnalyticsModel(
      totalResumesAnalyzed: (json['total_resumes_analyzed'] as num?)?.toInt() ?? 0,
      averageJobMatchPercentage: (json['average_job_match_percentage'] as num?)?.toDouble() ?? 0.0,
      latestAtsScore: (json['latest_ats_score'] as num?)?.toDouble() ?? 0.0,
      averageLearningProgress: (json['average_learning_progress'] as num?)?.toDouble() ?? 0.0,
      savedJobsCount: (json['saved_jobs_count'] as num?)?.toInt() ?? 0,
      bestMatchingJobs: (json['best_matching_jobs'] as List?)
              ?.map((e) => Map<String, dynamic>.from(e as Map))
              .toList() ??
          const [],
      mostCommonMissingSkills: (json['most_common_missing_skills'] as List?)
              ?.map((e) => Map<String, dynamic>.from(e as Map))
              .toList() ??
          const [],
      recentAnalysisHistory: (json['recent_analysis_history'] as List?)
              ?.map((e) => Map<String, dynamic>.from(e as Map))
              .toList() ??
          const [],
      learningStatusBreakdown: rawBreakdown.map((k, v) => MapEntry(k, (v as num).toInt())),
    );
  }
}
