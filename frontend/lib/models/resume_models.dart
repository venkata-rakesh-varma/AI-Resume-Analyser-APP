class ResumeProfileModel {
  final String? name;
  final String? email;
  final String? phone;
  final List<String> education;
  final List<String> technicalSkills;
  final List<String> programmingLanguages;
  final List<String> frameworks;
  final List<String> databases;
  final List<String> cloudTechnologies;
  final List<String> tools;
  final List<String> softSkills;
  final List<String> certifications;
  final List<String> projects;
  final List<String> experience;

  const ResumeProfileModel({
    this.name,
    this.email,
    this.phone,
    this.education = const [],
    this.technicalSkills = const [],
    this.programmingLanguages = const [],
    this.frameworks = const [],
    this.databases = const [],
    this.cloudTechnologies = const [],
    this.tools = const [],
    this.softSkills = const [],
    this.certifications = const [],
    this.projects = const [],
    this.experience = const [],
  });

  static List<String> _strList(dynamic value) {
    if (value is List) {
      return value.map((e) => e.toString()).toList();
    }
    return const [];
  }

  factory ResumeProfileModel.fromJson(Map<String, dynamic> json) {
    return ResumeProfileModel(
      name: json['name'] as String?,
      email: json['email'] as String?,
      phone: json['phone'] as String?,
      education: _strList(json['education']),
      technicalSkills: _strList(json['technical_skills']),
      programmingLanguages: _strList(json['programming_languages']),
      frameworks: _strList(json['frameworks']),
      databases: _strList(json['databases']),
      cloudTechnologies: _strList(json['cloud_technologies']),
      tools: _strList(json['tools']),
      softSkills: _strList(json['soft_skills']),
      certifications: _strList(json['certifications']),
      projects: _strList(json['projects']),
      experience: _strList(json['experience']),
    );
  }

  Map<String, dynamic> toJson() => {
        'name': name,
        'email': email,
        'phone': phone,
        'education': education,
        'technical_skills': technicalSkills,
        'programming_languages': programmingLanguages,
        'frameworks': frameworks,
        'databases': databases,
        'cloud_technologies': cloudTechnologies,
        'tools': tools,
        'soft_skills': softSkills,
        'certifications': certifications,
        'projects': projects,
        'experience': experience,
      };

  List<String> get allTechnicalSkills {
    final set = <String>{
      ...technicalSkills,
      ...programmingLanguages,
      ...frameworks,
      ...databases,
      ...cloudTechnologies,
      ...tools,
    };
    return set.where((s) => s.trim().isNotEmpty).toList();
  }
}

class ResumeUploadResult {
  final String fileId;
  final String filename;
  final String fileHash;
  final bool isDuplicate;
  final int? existingResumeId;
  final String extractedText;

  const ResumeUploadResult({
    required this.fileId,
    required this.filename,
    required this.fileHash,
    required this.isDuplicate,
    this.existingResumeId,
    required this.extractedText,
  });

  factory ResumeUploadResult.fromJson(Map<String, dynamic> json) {
    return ResumeUploadResult(
      fileId: json['file_id'] as String? ?? '',
      filename: json['filename'] as String? ?? 'resume',
      fileHash: json['file_hash'] as String? ?? '',
      isDuplicate: json['is_duplicate'] as bool? ?? false,
      existingResumeId: (json['existing_resume_id'] as num?)?.toInt(),
      extractedText: json['extracted_text'] as String? ?? '',
    );
  }
}

class ResumeHistoryItem {
  final int id;
  final String filename;
  final double? atsScore;
  final ResumeProfileModel profile;
  final List<String> skills;
  final String createdAt;
  final String? extractedText;

  const ResumeHistoryItem({
    required this.id,
    required this.filename,
    this.atsScore,
    required this.profile,
    this.skills = const [],
    this.createdAt = '',
    this.extractedText,
  });

  factory ResumeHistoryItem.fromJson(Map<String, dynamic> json) {
    return ResumeHistoryItem(
      id: (json['id'] as num).toInt(),
      filename: json['filename'] as String? ?? 'Resume',
      atsScore: (json['ats_score'] as num?)?.toDouble(),
      profile: ResumeProfileModel.fromJson(
        (json['profile'] as Map<String, dynamic>?) ?? const {},
      ),
      skills: (json['skills'] as List?)?.map((e) => e.toString()).toList() ?? const [],
      createdAt: json['created_at']?.toString() ?? '',
      extractedText: json['extracted_text'] as String?,
    );
  }
}

class WeakDescriptionModel {
  final String section;
  final String original;
  final String issue;
  final String suggestion;

  const WeakDescriptionModel({
    required this.section,
    required this.original,
    required this.issue,
    required this.suggestion,
  });

  factory WeakDescriptionModel.fromJson(Map<String, dynamic> json) {
    return WeakDescriptionModel(
      section: json['section'] as String? ?? '',
      original: json['original'] as String? ?? '',
      issue: json['issue'] as String? ?? '',
      suggestion: json['suggestion'] as String? ?? '',
    );
  }
}

class AtsScoreModel {
  final double atsScore;
  final String qualityRating;
  final Map<String, double> subScores;
  final List<String> missingSections;
  final List<String> formattingIssues;
  final List<String> matchedKeywords;
  final List<String> recommendedKeywords;
  final List<WeakDescriptionModel> weakDescriptions;
  final List<String> improvementSuggestions;

  const AtsScoreModel({
    required this.atsScore,
    required this.qualityRating,
    required this.subScores,
    this.missingSections = const [],
    this.formattingIssues = const [],
    this.matchedKeywords = const [],
    this.recommendedKeywords = const [],
    this.weakDescriptions = const [],
    this.improvementSuggestions = const [],
  });

  factory AtsScoreModel.fromJson(Map<String, dynamic> json) {
    final rawSub = (json['sub_scores'] as Map<String, dynamic>?) ?? const {};
    return AtsScoreModel(
      atsScore: (json['ats_score'] as num?)?.toDouble() ?? 0.0,
      qualityRating: json['quality_rating'] as String? ?? '',
      subScores: rawSub.map((k, v) => MapEntry(k, (v as num).toDouble())),
      missingSections: (json['missing_sections'] as List?)?.map((e) => e.toString()).toList() ?? const [],
      formattingIssues: (json['formatting_issues'] as List?)?.map((e) => e.toString()).toList() ?? const [],
      matchedKeywords: (json['matched_keywords'] as List?)?.map((e) => e.toString()).toList() ?? const [],
      recommendedKeywords: (json['recommended_keywords'] as List?)?.map((e) => e.toString()).toList() ?? const [],
      weakDescriptions: (json['weak_descriptions'] as List?)
              ?.map((e) => WeakDescriptionModel.fromJson(e as Map<String, dynamic>))
              .toList() ??
          const [],
      improvementSuggestions: (json['improvement_suggestions'] as List?)?.map((e) => e.toString()).toList() ?? const [],
    );
  }
}

class RewrittenItemModel {
  final String original;
  final String improved;
  final String rationale;

  const RewrittenItemModel({
    required this.original,
    required this.improved,
    required this.rationale,
  });

  factory RewrittenItemModel.fromJson(Map<String, dynamic> json) {
    return RewrittenItemModel(
      original: json['original'] as String? ?? '',
      improved: json['improved'] as String? ?? '',
      rationale: json['rationale'] as String? ?? '',
    );
  }
}

class ResumeImproveModel {
  final double overallQualityScore;
  final AtsScoreModel atsReport;
  final String professionalSummary;
  final List<RewrittenItemModel> improvedProjects;
  final List<RewrittenItemModel> improvedExperience;
  final List<String> improvementSuggestions;
  final String groundingNotice;

  const ResumeImproveModel({
    required this.overallQualityScore,
    required this.atsReport,
    required this.professionalSummary,
    this.improvedProjects = const [],
    this.improvedExperience = const [],
    this.improvementSuggestions = const [],
    required this.groundingNotice,
  });

  factory ResumeImproveModel.fromJson(Map<String, dynamic> json) {
    return ResumeImproveModel(
      overallQualityScore: (json['overall_quality_score'] as num?)?.toDouble() ?? 0.0,
      atsReport: AtsScoreModel.fromJson(json['ats_report'] as Map<String, dynamic>),
      professionalSummary: json['professional_summary'] as String? ?? '',
      improvedProjects: (json['improved_projects'] as List?)
              ?.map((e) => RewrittenItemModel.fromJson(e as Map<String, dynamic>))
              .toList() ??
          const [],
      improvedExperience: (json['improved_experience'] as List?)
              ?.map((e) => RewrittenItemModel.fromJson(e as Map<String, dynamic>))
              .toList() ??
          const [],
      improvementSuggestions: (json['improvement_suggestions'] as List?)?.map((e) => e.toString()).toList() ?? const [],
      groundingNotice: json['grounding_notice'] as String? ?? '',
    );
  }
}
