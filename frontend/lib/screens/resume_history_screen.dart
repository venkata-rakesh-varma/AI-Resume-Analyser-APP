import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/app_theme.dart';
import '../providers/resume_provider.dart';
import '../widgets/common_widgets.dart';

class ResumeHistoryScreen extends StatefulWidget {
  const ResumeHistoryScreen({super.key});

  @override
  State<ResumeHistoryScreen> createState() => _ResumeHistoryScreenState();
}

class _ResumeHistoryScreenState extends State<ResumeHistoryScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      context.read<ResumeProvider>().loadHistory();
    });
  }

  @override
  Widget build(BuildContext context) {
    final prov = context.watch<ResumeProvider>();

    return Scaffold(
      appBar: AppBar(
        title: const Text('Resume History'),
        actions: [
          IconButton(
            icon: const Icon(Icons.add),
            tooltip: 'Upload New Resume',
            onPressed: () => Navigator.of(context).pushNamed('/resume-upload'),
          ),
        ],
      ),
      body: prov.isLoadingHistory
          ? const Center(child: CircularProgressIndicator())
          : prov.history.isEmpty
              ? EmptyStateView(
                  icon: Icons.history,
                  title: 'No Saved Resumes Yet',
                  subtitle: 'Analyzed resumes will appear here for quick access and ATS tracking.',
                  actionLabel: 'Upload Resume',
                  onAction: () => Navigator.of(context).pushNamed('/resume-upload'),
                )
              : ListView.builder(
                  padding: const EdgeInsets.all(16),
                  itemCount: prov.history.length,
                  itemBuilder: (context, idx) {
                    final item = prov.history[idx];
                    return Card(
                      margin: const EdgeInsets.only(bottom: 10),
                      child: ListTile(
                        leading: const CircleAvatar(
                          backgroundColor: AppColors.primary,
                          child: Icon(Icons.description, color: Colors.white),
                        ),
                        title: Text(item.filename, style: const TextStyle(fontWeight: FontWeight.w700)),
                        subtitle: Text(
                          'Skills: ${item.skills.length}'
                          '${item.atsScore != null ? ' • ATS: ${item.atsScore!.toStringAsFixed(1)}%' : ''}',
                        ),
                        trailing: IconButton(
                          icon: const Icon(Icons.delete_outline, color: AppColors.error),
                          onPressed: () => prov.deleteHistoryItem(item.id),
                        ),
                        onTap: () async {
                          final ok = await prov.selectHistoryItem(item.id);
                          if (ok && context.mounted) {
                            Navigator.of(context).pushNamed('/resume-analysis');
                          }
                        },
                      ),
                    );
                  },
                ),
    );
  }
}
