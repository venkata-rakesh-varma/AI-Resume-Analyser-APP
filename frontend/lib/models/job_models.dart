class JobModel {
  final int id;
  final String title;
  final String company;
  final String description;
  final String experienceLevel;
  final String location;
  final List<String> skills;

  const JobModel({
    required this.id,
    required this.title,
    required this.company,
    required this.description,
    required this.experienceLevel,
    required this.location,
    this.skills = const [],
  });

  factory JobModel.fromJson(Map<String, dynamic> json) {
    return JobModel(
      id: (json['id'] as num?)?.toInt() ?? (json['job_id'] as num).toInt(),
      title: json['title'] as String? ?? '',
      company: json['company'] as String? ?? '',
      description: json['description'] as String? ?? '',
      experienceLevel: json['experience_level'] as String? ?? '',
      location: json['location'] as String? ?? '',
      skills: (json['skills'] as List?)?.map((e) => e.toString()).toList() ?? const [],
    );
  }
}

class SemanticMatchDetail {
  final String requiredSkill;
  final String? resumeSkill;
  final double similarity;
  final bool matched;
  final String matchType;

  const SemanticMatchDetail({
    required this.requiredSkill,
    this.resumeSkill,
    required this.similarity,
    required this.matched,
    required this.matchType,
  });

  factory SemanticMatchDetail.fromJson(Map<String, dynamic> json) {
    return SemanticMatchDetail(
      requiredSkill: json['required_skill'] as String? ?? '',
      resumeSkill: json['resume_skill'] as String?,
      similarity: (json['similarity'] as num?)?.toDouble() ?? 0.0,
      matched: json['matched'] as bool? ?? false,
      matchType: json['match_type'] as String? ?? 'none',
    );
  }
}

class ScoreBreakdownModel {
  final double skillScore;
  final double semanticScore;
  final double descriptionScore;
  final double experienceScore;
  final double locationScore;

  const ScoreBreakdownModel({
    required this.skillScore,
    required this.semanticScore,
    required this.descriptionScore,
    required this.experienceScore,
    required this.locationScore,
  });

  factory ScoreBreakdownModel.fromJson(Map<String, dynamic> json) {
    return ScoreBreakdownModel(
      skillScore: (json['skill_score'] as num?)?.toDouble() ?? 0.0,
      semanticScore: (json['semantic_score'] as num?)?.toDouble() ?? 0.0,
      descriptionScore: (json['description_score'] as num?)?.toDouble() ?? 0.0,
      experienceScore: (json['experience_score'] as num?)?.toDouble() ?? 0.0,
      locationScore: (json['location_score'] as num?)?.toDouble() ?? 0.0,
    );
  }
}

class JobRecommendationModel {
  final int jobId;
  final String title;
  final String company;
  final String description;
  final String location;
  final String experienceLevel;
  final double matchPercentage;
  final double skillMatchPercentage;
  final List<String> matchedSkills;
  final List<String> missingSkills;
  final List<SemanticMatchDetail> semanticDetails;
  final ScoreBreakdownModel? scoreBreakdown;
  final String explanation;
  final List<String> scoreReasons;

  const JobRecommendationModel({
    required this.jobId,
    required this.title,
    required this.company,
    required this.description,
    required this.location,
    required this.experienceLevel,
    required this.matchPercentage,
    required this.skillMatchPercentage,
    this.matchedSkills = const [],
    this.missingSkills = const [],
    this.semanticDetails = const [],
    this.scoreBreakdown,
    this.explanation = '',
    this.scoreReasons = const [],
  });

  factory JobRecommendationModel.fromJson(Map<String, dynamic> json) {
    return JobRecommendationModel(
      jobId: (json['job_id'] as num).toInt(),
      title: json['title'] as String? ?? '',
      company: json['company'] as String? ?? '',
      description: json['description'] as String? ?? '',
      location: json['location'] as String? ?? '',
      experienceLevel: json['experience_level'] as String? ?? '',
      matchPercentage: (json['match_percentage'] as num?)?.toDouble() ?? 0.0,
      skillMatchPercentage: (json['skill_match_percentage'] as num?)?.toDouble() ?? 0.0,
      matchedSkills: (json['matched_skills'] as List?)?.map((e) => e.toString()).toList() ?? const [],
      missingSkills: (json['missing_skills'] as List?)?.map((e) => e.toString()).toList() ?? const [],
      semanticDetails: (json['semantic_details'] as List?)
              ?.map((e) => SemanticMatchDetail.fromJson(e as Map<String, dynamic>))
              .toList() ??
          const [],
      scoreBreakdown: json['score_breakdown'] != null
          ? ScoreBreakdownModel.fromJson(json['score_breakdown'] as Map<String, dynamic>)
          : null,
      explanation: json['explanation'] as String? ?? '',
      scoreReasons: (json['score_reasons'] as List?)?.map((e) => e.toString()).toList() ?? const [],
    );
  }
}
