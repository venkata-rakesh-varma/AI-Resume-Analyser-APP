import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:url_launcher/url_launcher.dart';

import '../core/app_theme.dart';
import '../models/learning_models.dart';
import '../providers/learning_provider.dart';
import '../widgets/common_widgets.dart';

class LearningRecommendationsScreen extends StatefulWidget {
  const LearningRecommendationsScreen({super.key});

  @override
  State<LearningRecommendationsScreen> createState() =>
      _LearningRecommendationsScreenState();
}

class _LearningRecommendationsScreenState
    extends State<LearningRecommendationsScreen> {
  final _searchCtrl = TextEditingController();

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final prov = context.read<LearningProvider>();
      if (prov.resources.isEmpty) {
        prov.loadResources();
      }
      prov.loadProgress();
    });
  }

  @override
  void dispose() {
    _searchCtrl.dispose();
    super.dispose();
  }

  Future<void> _openUrl(String? url) async {
    if (url == null || url.isEmpty) return;
    final uri = Uri.tryParse(url);
    if (uri != null) {
      await launchUrl(uri, mode: LaunchMode.externalApplication);
    }
  }

  @override
  Widget build(BuildContext context) {
    final prov = context.watch<LearningProvider>();
    final items = prov.recommendedResources.isNotEmpty
        ? prov.recommendedResources
        : prov.resources;

    return Scaffold(
      appBar: AppBar(title: const Text('Learning Recommendations')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          if (prov.error != null) ErrorBanner(message: prov.error!),
          Row(
            children: [
              Expanded(
                child: TextField(
                  controller: _searchCtrl,
                  decoration: const InputDecoration(
                    labelText: 'Filter by Skill (e.g., Python, Docker, SQL)',
                    prefixIcon: Icon(Icons.search),
                  ),
                ),
              ),
              const SizedBox(width: 8),
              ElevatedButton(
                onPressed: () {
                  final text = _searchCtrl.text.trim();
                  if (text.isEmpty) {
                    prov.loadResources();
                  } else {
                    prov.loadRecommended(skills: [text]);
                  }
                },
                child: const Text('Filter'),
              ),
            ],
          ),
          const SizedBox(height: 14),
          if (prov.isLoading)
            const Padding(
              padding: EdgeInsets.all(32),
              child: Center(child: CircularProgressIndicator()),
            )
          else if (items.isEmpty)
            const EmptyStateView(
              icon: Icons.menu_book_outlined,
              title: 'No Resources Found',
              subtitle: 'Try another skill keyword or clear the filter.',
            )
          else
            ...items.map((res) => _resourceCard(context, prov, res)),
        ],
      ),
    );
  }

  Widget _resourceCard(
    BuildContext context,
    LearningProvider prov,
    LearningResourceModel res,
  ) {
    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Chip(
                  label: Text(res.skillName),
                  backgroundColor: AppColors.primary.withValues(alpha: 0.1),
                ),
                const SizedBox(width: 8),
                if (res.coversSkills.length > 1)
                  Text(
                    'Covers ${res.coversSkills.join(', ')}',
                    style: const TextStyle(fontSize: 11, color: AppColors.textSecondary),
                  ),
              ],
            ),
            const SizedBox(height: 6),
            Text(
              res.title,
              style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
            ),
            if (res.description != null && res.description!.isNotEmpty) ...[
              const SizedBox(height: 6),
              Text(
                res.description!,
                style: const TextStyle(fontSize: 13, color: AppColors.textSecondary),
              ),
            ],
            const SizedBox(height: 10),
            Wrap(
              spacing: 8,
              children: [
                if (res.url != null && res.url!.isNotEmpty)
                  OutlinedButton.icon(
                    icon: const Icon(Icons.open_in_new, size: 16),
                    label: const Text('Open Resource'),
                    onPressed: () => _openUrl(res.url),
                  ),
                TextButton.icon(
                  icon: const Icon(Icons.play_arrow, size: 16),
                  label: const Text('Start'),
                  onPressed: () async {
                    await prov.updateProgress(
                      skillName: res.skillName,
                      resourceId: res.id,
                      status: 'in_progress',
                      progressPercent: 25.0,
                    );
                    if (context.mounted) {
                      ScaffoldMessenger.of(context).showSnackBar(
                        SnackBar(content: Text('Marked ${res.skillName} as In Progress')),
                      );
                    }
                  },
                ),
                TextButton.icon(
                  icon: const Icon(Icons.check_circle_outline, size: 16),
                  label: const Text('Complete'),
                  onPressed: () async {
                    await prov.updateProgress(
                      skillName: res.skillName,
                      resourceId: res.id,
                      status: 'completed',
                      progressPercent: 100.0,
                    );
                    if (context.mounted) {
                      ScaffoldMessenger.of(context).showSnackBar(
                        SnackBar(content: Text('Completed ${res.skillName}!')),
                      );
                    }
                  },
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
