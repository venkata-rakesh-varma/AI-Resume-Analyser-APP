import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/app_theme.dart';
import '../providers/job_provider.dart';
import '../providers/learning_provider.dart';
import '../providers/resume_provider.dart';
import '../widgets/common_widgets.dart';

class SkillGapScreen extends StatefulWidget {
  const SkillGapScreen({super.key});

  @override
  State<SkillGapScreen> createState() => _SkillGapScreenState();
}

class _SkillGapScreenState extends State<SkillGapScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final profile = context.read<ResumeProvider>().currentProfile;
      final jobProv = context.read<JobProvider>();
      if (profile != null && jobProv.skillGapReport == null) {
        jobProv.loadSkillGaps(profile: profile);
      }
    });
  }

  Color _priorityColor(String level) {
    switch (level.toLowerCase()) {
      case 'high':
        return AppColors.error;
      case 'medium':
        return AppColors.warning;
      default:
        return AppColors.secondary;
    }
  }

  @override
  Widget build(BuildContext context) {
    final jobProv = context.watch<JobProvider>();
    final profile = context.watch<ResumeProvider>().currentProfile;
    final report = jobProv.skillGapReport;

    if (profile == null) {
      return Scaffold(
        appBar: AppBar(title: const Text('Skill Gap Analysis')),
        body: EmptyStateView(
          icon: Icons.analytics_outlined,
          title: 'Analyze a Resume First',
          subtitle: 'Upload or analyze a resume to uncover prioritized missing skills across jobs.',
          actionLabel: 'Upload Resume',
          onAction: () => Navigator.of(context).pushNamed('/resume-upload'),
        ),
      );
    }

    return Scaffold(
      appBar: AppBar(
        title: const Text('Skill Gap Analysis'),
        actions: [
          IconButton(
            icon: const Icon(Icons.refresh),
            onPressed: () => jobProv.loadSkillGaps(profile: profile),
          ),
        ],
      ),
      body: jobProv.isLoading
          ? const Center(child: CircularProgressIndicator())
          : report == null
              ? const Center(child: Text('Loading skill gap report...'))
              : ListView(
                  padding: const EdgeInsets.all(16),
                  children: [
                    if (jobProv.error != null) ErrorBanner(message: jobProv.error!),
                    SectionCard(
                      title: 'Summary',
                      icon: Icons.summarize_outlined,
                      child: Wrap(
                        spacing: 16,
                        runSpacing: 8,
                        children: [
                          Text('Jobs Analyzed: ${report.summary['total_jobs_analyzed'] ?? 0}'),
                          Text('Missing Skills: ${report.summary['total_unique_missing_skills'] ?? 0}'),
                          Text('High Priority: ${report.summary['high_priority_count'] ?? 0}'),
                          Text('Resources Found: ${report.summary['resources_found_count'] ?? 0}'),
                        ],
                      ),
                    ),
                    if (report.skillsWithoutResources.isNotEmpty)
                      SectionCard(
                        title: 'Skills Without Curated Resources',
                        icon: Icons.info_outline,
                        child: SkillChipGroup(
                          skills: report.skillsWithoutResources,
                          color: AppColors.textSecondary,
                        ),
                      ),
                    const Padding(
                      padding: EdgeInsets.symmetric(vertical: 6),
                      child: Text(
                        'Prioritized Missing Skills',
                        style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
                      ),
                    ),
                    ...report.prioritizedMissingSkills.map((gap) {
                      final color = _priorityColor(gap.priorityLevel);
                      return Card(
                        margin: const EdgeInsets.only(bottom: 10),
                        child: Padding(
                          padding: const EdgeInsets.all(14),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Row(
                                children: [
                                  Expanded(
                                    child: Text(
                                      gap.skill.toUpperCase(),
                                      style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 15),
                                    ),
                                  ),
                                  Container(
                                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                                    decoration: BoxDecoration(
                                      color: color.withValues(alpha: 0.12),
                                      borderRadius: BorderRadius.circular(14),
                                    ),
                                    child: Text(
                                      '${gap.priorityLevel.toUpperCase()} (${gap.priorityScore.toStringAsFixed(0)})',
                                      style: TextStyle(
                                        color: color,
                                        fontWeight: FontWeight.w700,
                                        fontSize: 11,
                                      ),
                                    ),
                                  ),
                                ],
                              ),
                              const SizedBox(height: 6),
                              Text(
                                'Needed in ${gap.frequency} job(s): ${gap.jobTitles.join(', ')}',
                                style: const TextStyle(fontSize: 12, color: AppColors.textSecondary),
                              ),
                              if (!gap.hasResources && gap.note != null) ...[
                                const SizedBox(height: 6),
                                Text(
                                  gap.note!,
                                  style: const TextStyle(fontSize: 12, color: AppColors.warning),
                                ),
                              ],
                              const SizedBox(height: 10),
                              Row(
                                children: [
                                  TextButton.icon(
                                    icon: const Icon(Icons.menu_book, size: 18),
                                    label: Text('Resources (${gap.resources.length})'),
                                    onPressed: () {
                                      context.read<LearningProvider>().loadRecommended(
                                            skills: [gap.skill],
                                          );
                                      Navigator.of(context).pushNamed('/learning');
                                    },
                                  ),
                                  TextButton.icon(
                                    icon: const Icon(Icons.smart_toy_outlined, size: 18),
                                    label: const Text('Ask AI'),
                                    onPressed: () => Navigator.of(context).pushNamed('/ai-chat'),
                                  ),
                                ],
                              ),
                            ],
                          ),
                        ),
                      );
                    }),
                    const SizedBox(height: 8),
                    ElevatedButton.icon(
                      icon: const Icon(Icons.school),
                      label: const Text('View All Recommended Resources'),
                      onPressed: () {
                        final missing = report.prioritizedMissingSkills.map((g) => g.skill).toList();
                        context.read<LearningProvider>().loadRecommended(skills: missing);
                        Navigator.of(context).pushNamed('/learning');
                      },
                    ),
                  ],
                ),
    );
  }
}
