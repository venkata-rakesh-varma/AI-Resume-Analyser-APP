import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/app_theme.dart';
import '../models/job_models.dart';
import '../providers/job_provider.dart';
import '../widgets/charts_widgets.dart';
import '../widgets/common_widgets.dart';
import 'resume_improvement_screen.dart';

class JobDetailsScreen extends StatelessWidget {
  const JobDetailsScreen({super.key, this.recommendation, this.job});

  final JobRecommendationModel? recommendation;
  final JobModel? job;

  @override
  Widget build(BuildContext context) {
    final jobId = recommendation?.jobId ?? job?.id ?? 0;
    final title = recommendation?.title ?? job?.title ?? 'Job Details';
    final company = recommendation?.company ?? job?.company ?? '';
    final location = recommendation?.location ?? job?.location ?? '';
    final level = recommendation?.experienceLevel ?? job?.experienceLevel ?? '';
    final description = recommendation?.description ?? job?.description ?? '';

    final jobProv = context.watch<JobProvider>();
    final saved = jobProv.isJobSaved(jobId);

    return Scaffold(
      appBar: AppBar(
        title: Text(title),
        actions: [
          IconButton(
            icon: Icon(saved ? Icons.bookmark : Icons.bookmark_border),
            onPressed: jobId > 0 ? () => jobProv.toggleSaveJob(jobId) : null,
          ),
        ],
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            SectionCard(
              title: title,
              icon: Icons.business,
              trailing: recommendation != null
                  ? Chip(
                      label: Text('${recommendation!.matchPercentage.toStringAsFixed(1)}% Match'),
                      backgroundColor: AppColors.primary.withValues(alpha: 0.12),
                    )
                  : null,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    '$company • $location • $level',
                    style: const TextStyle(fontWeight: FontWeight.w600, color: AppColors.textSecondary),
                  ),
                  const SizedBox(height: 10),
                  Text(description, style: const TextStyle(height: 1.45)),
                ],
              ),
            ),
            if (recommendation != null) ...[
              SectionCard(
                title: 'Explainable Score Breakdown',
                icon: Icons.analytics_outlined,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Center(
                      child: ScoreDonutChart(
                        score: recommendation!.matchPercentage,
                        label: 'Overall Match',
                        color: recommendation!.matchPercentage >= 70
                            ? AppColors.success
                            : AppColors.primary,
                      ),
                    ),
                    const SizedBox(height: 12),
                    if (recommendation!.scoreBreakdown != null) ...[
                      _scoreBar('Skill Match', recommendation!.scoreBreakdown!.skillScore),
                      _scoreBar('Semantic Fit', recommendation!.scoreBreakdown!.semanticScore),
                      _scoreBar('Description Match', recommendation!.scoreBreakdown!.descriptionScore),
                      _scoreBar('Experience Fit', recommendation!.scoreBreakdown!.experienceScore),
                      _scoreBar('Location Fit', recommendation!.scoreBreakdown!.locationScore),
                    ],
                    const SizedBox(height: 10),
                    if (recommendation!.explanation.isNotEmpty)
                      Text(
                        recommendation!.explanation,
                        style: const TextStyle(fontSize: 12, color: AppColors.textSecondary),
                      ),
                    const SizedBox(height: 8),
                    ...recommendation!.scoreReasons.map(
                      (r) => Padding(
                        padding: const EdgeInsets.only(bottom: 4),
                        child: Text('• $r', style: const TextStyle(fontSize: 13)),
                      ),
                    ),
                  ],
                ),
              ),
              SectionCard(
                title: 'Matched Skills',
                icon: Icons.check_circle_outline,
                child: SkillChipGroup(
                  skills: recommendation!.matchedSkills,
                  color: AppColors.success,
                ),
              ),
              SectionCard(
                title: 'Missing Skills',
                icon: Icons.warning_amber_rounded,
                child: SkillChipGroup(
                  skills: recommendation!.missingSkills,
                  color: AppColors.warning,
                ),
              ),
            ] else if (job != null) ...[
              SectionCard(
                title: 'Required Skills',
                icon: Icons.code,
                child: SkillChipGroup(skills: job!.skills),
              ),
            ],
            ElevatedButton.icon(
              icon: const Icon(Icons.auto_fix_high),
              label: const Text('Tailor & Improve Resume for This Job'),
              onPressed: () {
                Navigator.of(context).push(
                  MaterialPageRoute(
                    builder: (_) => ResumeImprovementScreen(initialJobId: jobId),
                  ),
                );
              },
            ),
          ],
        ),
      ),
    );
  }

  Widget _scoreBar(String label, double score) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(label, style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600)),
              Text('${score.toStringAsFixed(1)}%', style: const TextStyle(fontSize: 12)),
            ],
          ),
          const SizedBox(height: 4),
          LinearProgressIndicator(
            value: (score / 100).clamp(0.0, 1.0),
            minHeight: 7,
            borderRadius: BorderRadius.circular(4),
          ),
        ],
      ),
    );
  }
}
