import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/app_theme.dart';
import '../providers/job_provider.dart';
import '../providers/resume_provider.dart';
import '../widgets/charts_widgets.dart';
import '../widgets/common_widgets.dart';

class ResumeImprovementScreen extends StatefulWidget {
  const ResumeImprovementScreen({super.key, this.initialJobId});

  final int? initialJobId;

  @override
  State<ResumeImprovementScreen> createState() =>
      _ResumeImprovementScreenState();
}

class _ResumeImprovementScreenState extends State<ResumeImprovementScreen> {
  int? _selectedJobId;
  final _jobDescCtrl = TextEditingController();

  @override
  void initState() {
    super.initState();
    _selectedJobId = widget.initialJobId;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final jobProv = context.read<JobProvider>();
      if (jobProv.allJobs.isEmpty) {
        jobProv.loadJobs();
      }
      final resumeProv = context.read<ResumeProvider>();
      if (resumeProv.currentResumeText != null && resumeProv.atsReport == null) {
        resumeProv.runAtsCheck(jobId: _selectedJobId);
      }
    });
  }

  @override
  void dispose() {
    _jobDescCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final resumeProv = context.watch<ResumeProvider>();
    final jobProv = context.watch<JobProvider>();

    if (resumeProv.currentResumeText == null) {
      return Scaffold(
        appBar: AppBar(title: const Text('Resume Improvement & ATS')),
        body: EmptyStateView(
          icon: Icons.auto_fix_high,
          title: 'No Resume Loaded',
          subtitle: 'Upload a resume or open one from Resume History to run ATS scoring and AI improvements.',
          actionLabel: 'Upload Resume',
          onAction: () => Navigator.of(context).pushNamed('/resume-upload'),
        ),
      );
    }

    final ats = resumeProv.atsReport;
    final improved = resumeProv.improveReport;

    return Scaffold(
      appBar: AppBar(title: const Text('Resume Improvement & ATS')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          if (resumeProv.error != null) ErrorBanner(message: resumeProv.error!),
          SectionCard(
            title: 'Target Role (Optional)',
            icon: Icons.track_changes,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                DropdownButtonFormField<int?>(
                  initialValue: _selectedJobId,
                  decoration: const InputDecoration(labelText: 'Compare Against Seeded Job'),
                  items: [
                    const DropdownMenuItem<int?>(value: null, child: Text('General ATS Audit')),
                    ...jobProv.allJobs.map(
                      (j) => DropdownMenuItem<int?>(
                        value: j.id,
                        child: Text('${j.title} (${j.company})'),
                      ),
                    ),
                  ],
                  onChanged: (v) => setState(() => _selectedJobId = v),
                ),
                const SizedBox(height: 10),
                TextField(
                  controller: _jobDescCtrl,
                  maxLines: 3,
                  decoration: const InputDecoration(
                    labelText: 'Or Paste Custom Job Description',
                  ),
                ),
                const SizedBox(height: 12),
                Wrap(
                  spacing: 10,
                  runSpacing: 10,
                  children: [
                    OutlinedButton.icon(
                      icon: const Icon(Icons.fact_check_outlined),
                      label: const Text('Run ATS Check'),
                      onPressed: resumeProv.isImproving
                          ? null
                          : () => resumeProv.runAtsCheck(
                                jobId: _selectedJobId,
                                jobDescription: _jobDescCtrl.text.trim(),
                              ),
                    ),
                    ElevatedButton.icon(
                      icon: const Icon(Icons.auto_fix_high),
                      label: const Text('AI Improve Resume'),
                      onPressed: resumeProv.isImproving
                          ? null
                          : () => resumeProv.runAiImprovement(
                                jobId: _selectedJobId,
                                jobDescription: _jobDescCtrl.text.trim(),
                              ),
                    ),
                  ],
                ),
                if (resumeProv.isImproving) ...[
                  const SizedBox(height: 12),
                  const LinearProgressIndicator(),
                ],
              ],
            ),
          ),
          if (ats != null) ...[
            SectionCard(
              title: 'ATS Score: ${ats.qualityRating}',
              icon: Icons.speed,
              child: Column(
                children: [
                  ScoreDonutChart(
                    score: ats.atsScore,
                    label: ats.qualityRating,
                    color: ats.atsScore >= 75 ? AppColors.success : AppColors.warning,
                  ),
                  const SizedBox(height: 14),
                  ...ats.subScores.entries.map(
                    (e) => Padding(
                      padding: const EdgeInsets.only(bottom: 8),
                      child: Row(
                        children: [
                          Expanded(
                            flex: 2,
                            child: Text(
                              e.key.replaceAll('_', ' ').toUpperCase(),
                              style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w600),
                            ),
                          ),
                          Expanded(
                            flex: 3,
                            child: LinearProgressIndicator(
                              value: (e.value / 100).clamp(0.0, 1.0),
                              minHeight: 7,
                              borderRadius: BorderRadius.circular(4),
                            ),
                          ),
                          const SizedBox(width: 8),
                          Text('${e.value.toStringAsFixed(0)}%', style: const TextStyle(fontSize: 12)),
                        ],
                      ),
                    ),
                  ),
                ],
              ),
            ),
            if (ats.recommendedKeywords.isNotEmpty)
              SectionCard(
                title: 'Recommended Keywords for Target Role',
                icon: Icons.key_outlined,
                child: SkillChipGroup(
                  skills: ats.recommendedKeywords,
                  color: AppColors.warning,
                ),
              ),
            if (ats.weakDescriptions.isNotEmpty)
              SectionCard(
                title: 'Weak Descriptions Detected',
                icon: Icons.edit_note,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: ats.weakDescriptions
                      .map(
                        (w) => Padding(
                          padding: const EdgeInsets.only(bottom: 10),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text('${w.section}: "${w.original}"',
                                  style: const TextStyle(fontWeight: FontWeight.w600)),
                              Text('Issue: ${w.issue}',
                                  style: const TextStyle(color: AppColors.error, fontSize: 12)),
                              Text('Tip: ${w.suggestion}',
                                  style: const TextStyle(color: AppColors.textSecondary, fontSize: 12)),
                            ],
                          ),
                        ),
                      )
                      .toList(),
                ),
              ),
          ],
          if (improved != null) ...[
            SectionCard(
              title: 'Truthful Professional Summary',
              icon: Icons.person_pin,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(improved.professionalSummary, style: const TextStyle(height: 1.45)),
                  const SizedBox(height: 10),
                  Text(
                    improved.groundingNotice,
                    style: const TextStyle(fontSize: 11, color: AppColors.secondary),
                  ),
                ],
              ),
            ),
            if (improved.improvedProjects.isNotEmpty)
              SectionCard(
                title: 'Improved Project Descriptions',
                icon: Icons.build,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: improved.improvedProjects
                      .map((p) => _rewriteTile(p.original, p.improved, p.rationale))
                      .toList(),
                ),
              ),
            if (improved.improvedExperience.isNotEmpty)
              SectionCard(
                title: 'Improved Experience Descriptions',
                icon: Icons.work,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: improved.improvedExperience
                      .map((e) => _rewriteTile(e.original, e.improved, e.rationale))
                      .toList(),
                ),
              ),
          ],
        ],
      ),
    );
  }

  Widget _rewriteTile(String original, String improved, String rationale) {
    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: AppColors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('Original: $original',
              style: const TextStyle(fontSize: 12, color: AppColors.textSecondary)),
          const SizedBox(height: 6),
          Text('Improved: $improved',
              style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600)),
          const SizedBox(height: 4),
          Text('Why: $rationale',
              style: const TextStyle(fontSize: 11, color: AppColors.primary)),
        ],
      ),
    );
  }
}
