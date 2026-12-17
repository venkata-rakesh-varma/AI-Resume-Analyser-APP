class LearningResourceModel {
  final int id;
  final String title;
  final String skillName;
  final String? url;
  final String? description;
  final List<String> coversSkills;
  final double priorityScore;

  const LearningResourceModel({
    required this.id,
    required this.title,
    required this.skillName,
    this.url,
    this.description,
    this.coversSkills = const [],
    this.priorityScore = 0.0,
  });

  factory LearningResourceModel.fromJson(Map<String, dynamic> json) {
    return LearningResourceModel(
      id: (json['id'] as num).toInt(),
      title: json['title'] as String? ?? '',
      skillName: json['skill_name'] as String? ?? '',
      url: json['url'] as String?,
      description: json['description'] as String?,
      coversSkills: (json['covers_skills'] as List?)?.map((e) => e.toString()).toList() ?? const [],
      priorityScore: (json['priority_score'] as num?)?.toDouble() ?? 0.0,
    );
  }
}

class PrioritizedSkillGapModel {
  final String skill;
  final int frequency;
  final List<String> jobTitles;
  final double priorityScore;
  final String priorityLevel;
  final bool hasResources;
  final List<LearningResourceModel> resources;
  final String? note;

  const PrioritizedSkillGapModel({
    required this.skill,
    required this.frequency,
    this.jobTitles = const [],
    required this.priorityScore,
    required this.priorityLevel,
    required this.hasResources,
    this.resources = const [],
    this.note,
  });

  factory PrioritizedSkillGapModel.fromJson(Map<String, dynamic> json) {
    return PrioritizedSkillGapModel(
      skill: json['skill'] as String? ?? '',
      frequency: (json['frequency'] as num?)?.toInt() ?? 0,
      jobTitles: (json['job_titles'] as List?)?.map((e) => e.toString()).toList() ?? const [],
      priorityScore: (json['priority_score'] as num?)?.toDouble() ?? 0.0,
      priorityLevel: json['priority_level'] as String? ?? 'low',
      hasResources: json['has_resources'] as bool? ?? false,
      resources: (json['resources'] as List?)
              ?.map((e) => LearningResourceModel.fromJson(e as Map<String, dynamic>))
              .toList() ??
          const [],
      note: json['note'] as String?,
    );
  }
}

class SkillGapReportModel {
  final List<PrioritizedSkillGapModel> prioritizedMissingSkills;
  final List<LearningResourceModel> recommendedResources;
  final List<String> skillsWithoutResources;
  final Map<String, dynamic> summary;

  const SkillGapReportModel({
    this.prioritizedMissingSkills = const [],
    this.recommendedResources = const [],
    this.skillsWithoutResources = const [],
    this.summary = const {},
  });

  factory SkillGapReportModel.fromJson(Map<String, dynamic> json) {
    return SkillGapReportModel(
      prioritizedMissingSkills: (json['prioritized_missing_skills'] as List?)
              ?.map((e) => PrioritizedSkillGapModel.fromJson(e as Map<String, dynamic>))
              .toList() ??
          const [],
      recommendedResources: (json['recommended_resources'] as List?)
              ?.map((e) => LearningResourceModel.fromJson(e as Map<String, dynamic>))
              .toList() ??
          const [],
      skillsWithoutResources:
          (json['skills_without_resources'] as List?)?.map((e) => e.toString()).toList() ?? const [],
      summary: (json['summary'] as Map<String, dynamic>?) ?? const {},
    );
  }
}

class SourceRefModel {
  final String title;
  final String skillName;
  final String? url;
  final String excerpt;
  final double score;

  const SourceRefModel({
    required this.title,
    required this.skillName,
    this.url,
    required this.excerpt,
    required this.score,
  });

  factory SourceRefModel.fromJson(Map<String, dynamic> json) {
    return SourceRefModel(
      title: json['title'] as String? ?? '',
      skillName: json['skill_name'] as String? ?? '',
      url: json['url'] as String?,
      excerpt: json['excerpt'] as String? ?? '',
      score: (json['score'] as num?)?.toDouble() ?? 0.0,
    );
  }
}

class ChatMessageModel {
  final String role;
  final String content;
  final bool grounded;
  final List<SourceRefModel> sources;

  const ChatMessageModel({
    required this.role,
    required this.content,
    this.grounded = true,
    this.sources = const [],
  });
}

class LearningProgressModel {
  final int id;
  final String skillName;
  final int? resourceId;
  final String? resourceTitle;
  final String? resourceUrl;
  final String status;
  final double progressPercent;
  final String? notes;

  const LearningProgressModel({
    required this.id,
    required this.skillName,
    this.resourceId,
    this.resourceTitle,
    this.resourceUrl,
    required this.status,
    required this.progressPercent,
    this.notes,
  });

  factory LearningProgressModel.fromJson(Map<String, dynamic> json) {
    return LearningProgressModel(
      id: (json['id'] as num).toInt(),
      skillName: json['skill_name'] as String? ?? '',
      resourceId: (json['resource_id'] as num?)?.toInt(),
      resourceTitle: json['resource_title'] as String?,
      resourceUrl: json['resource_url'] as String?,
      status: json['status'] as String? ?? 'not_started',
      progressPercent: (json['progress_percent'] as num?)?.toDouble() ?? 0.0,
      notes: json['notes'] as String?,
    );
  }
}
