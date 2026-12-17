import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/app_theme.dart';
import '../providers/auth_provider.dart';
import '../providers/job_provider.dart';
import '../providers/resume_provider.dart';
import '../widgets/charts_widgets.dart';
import '../widgets/common_widgets.dart';

class ResumeAnalysisScreen extends StatelessWidget {
  const ResumeAnalysisScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final resumeProv = context.watch<ResumeProvider>();
    final profile = resumeProv.currentProfile;

    if (profile == null) {
      return Scaffold(
        appBar: AppBar(title: const Text('Resume Analysis')),
        body: EmptyStateView(
          icon: Icons.description_outlined,
          title: 'No Resume Analyzed Yet',
          subtitle: 'Upload a PDF/DOCX resume or select one from your history.',
          actionLabel: 'Upload Resume',
          onAction: () => Navigator.of(context).pushNamed('/resume-upload'),
        ),
      );
    }

    return Scaffold(
      appBar: AppBar(title: const Text('Resume Analysis Results')),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            SectionCard(
              title: profile.name ?? 'Candidate Profile',
              icon: Icons.person,
              child: Row(
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        if (profile.email != null) Text('Email: ${profile.email}'),
                        if (profile.phone != null) Text('Phone: ${profile.phone}'),
                        const SizedBox(height: 8),
                        Text(
                          '${profile.allTechnicalSkills.length} technical skills extracted',
                          style: const TextStyle(
                            fontWeight: FontWeight.w700,
                            color: AppColors.primary,
                          ),
                        ),
                      ],
                    ),
                  ),
                  if (resumeProv.currentAtsScore != null)
                    ScoreDonutChart(
                      score: resumeProv.currentAtsScore!,
                      label: 'ATS Score',
                      color: AppColors.secondary,
                    ),
                ],
              ),
            ),
            Wrap(
              spacing: 10,
              runSpacing: 10,
              children: [
                ElevatedButton.icon(
                  icon: const Icon(Icons.work_outline),
                  label: const Text('Match Jobs'),
                  onPressed: () {
                    final user = context.read<AuthProvider>().user;
                    context.read<JobProvider>().loadRecommendations(
                          profile: profile,
                          resumeText: resumeProv.currentResumeText,
                          preferredLocation: user?.preferredLocation,
                          preferredExperienceLevel: user?.experienceLevel,
                          yearsOfExperience: user?.yearsOfExperience,
                        );
                    Navigator.of(context).pushNamed('/jobs');
                  },
                ),
                ElevatedButton.icon(
                  style: ElevatedButton.styleFrom(backgroundColor: AppColors.secondary),
                  icon: const Icon(Icons.analytics_outlined),
                  label: const Text('Skill Gaps'),
                  onPressed: () {
                    context.read<JobProvider>().loadSkillGaps(profile: profile);
                    Navigator.of(context).pushNamed('/skill-gap');
                  },
                ),
                OutlinedButton.icon(
                  icon: const Icon(Icons.auto_fix_high),
                  label: const Text('Improve Resume'),
                  onPressed: () => Navigator.of(context).pushNamed('/resume-improve'),
                ),
              ],
            ),
            const SizedBox(height: 16),
            SectionCard(
              title: 'Technical Skills',
              icon: Icons.code,
              child: SkillChipGroup(skills: profile.allTechnicalSkills),
            ),
            SectionCard(
              title: 'Programming Languages & Frameworks',
              icon: Icons.layers,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text('Languages', style: TextStyle(fontWeight: FontWeight.w600)),
                  const SizedBox(height: 6),
                  SkillChipGroup(skills: profile.programmingLanguages, color: AppColors.secondary),
                  const SizedBox(height: 12),
                  const Text('Frameworks & Databases', style: TextStyle(fontWeight: FontWeight.w600)),
                  const SizedBox(height: 6),
                  SkillChipGroup(
                    skills: [...profile.frameworks, ...profile.databases],
                    color: AppColors.primaryLight,
                  ),
                ],
              ),
            ),
            SectionCard(
              title: 'Cloud & Tools',
              icon: Icons.cloud_outlined,
              child: SkillChipGroup(
                skills: [...profile.cloudTechnologies, ...profile.tools],
                color: AppColors.warning,
              ),
            ),
            SectionCard(
              title: 'Projects (${profile.projects.length})',
              icon: Icons.build_outlined,
              child: profile.projects.isEmpty
                  ? const Text('No projects extracted')
                  : Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: profile.projects
                          .map((p) => Padding(
                                padding: const EdgeInsets.only(bottom: 8),
                                child: Text('• $p'),
                              ))
                          .toList(),
                    ),
            ),
            SectionCard(
              title: 'Experience (${profile.experience.length})',
              icon: Icons.badge_outlined,
              child: profile.experience.isEmpty
                  ? const Text('No experience extracted')
                  : Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: profile.experience
                          .map((e) => Padding(
                                padding: const EdgeInsets.only(bottom: 8),
                                child: Text('• $e'),
                              ))
                          .toList(),
                    ),
            ),
            SectionCard(
              title: 'Education & Certifications',
              icon: Icons.school_outlined,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  ...profile.education.map((e) => Text('• $e')),
                  ...profile.certifications.map((c) => Text('• Cert: $c')),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}
