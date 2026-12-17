import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../core/app_theme.dart';
import '../providers/resume_provider.dart';
import '../widgets/common_widgets.dart';

class ResumeUploadScreen extends StatefulWidget {
  const ResumeUploadScreen({super.key});

  @override
  State<ResumeUploadScreen> createState() => _ResumeUploadScreenState();
}

class _ResumeUploadScreenState extends State<ResumeUploadScreen> {
  final _textCtrl = TextEditingController();
  String? _selectedFilename;

  @override
  void dispose() {
    _textCtrl.dispose();
    super.dispose();
  }

  Future<void> _pickAndUpload() async {
    final file = await FilePicker.pickFile(
      type: FileType.custom,
      allowedExtensions: ['pdf', 'docx'],
    );
    if (file == null) return;

    final bytes = await file.xFile.readAsBytes();
    if (bytes.isEmpty) return;

    setState(() => _selectedFilename = file.name);
    if (!mounted) return;

    final resumeProv = context.read<ResumeProvider>();
    final ok = await resumeProv.uploadAndAnalyze(bytes: bytes, filename: file.name);
    if (ok && mounted) {
      if (resumeProv.lastUpload?.isDuplicate == true) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Note: You uploaded this exact file previously.')),
        );
      }
      Navigator.of(context).pushNamed('/resume-analysis');
    }
  }

  Future<void> _analyzeText() async {
    final text = _textCtrl.text.trim();
    if (text.length < 50) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Please enter at least 50 characters of resume text.')),
      );
      return;
    }
    final resumeProv = context.read<ResumeProvider>();
    final ok = await resumeProv.analyzePastedText(text);
    if (ok && mounted) {
      Navigator.of(context).pushNamed('/resume-analysis');
    }
  }

  @override
  Widget build(BuildContext context) {
    final resumeProv = context.watch<ResumeProvider>();
    final busy = resumeProv.isUploading || resumeProv.isAnalyzing;

    return Scaffold(
      appBar: AppBar(title: const Text('Upload & Analyze Resume')),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            if (resumeProv.error != null) ErrorBanner(message: resumeProv.error!),
            SectionCard(
              title: 'Upload PDF or DOCX',
              icon: Icons.upload_file,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const Text(
                    'Select a PDF or DOCX resume (max 10 MB). Text is extracted and parsed locally using Ollama AI.',
                    style: TextStyle(color: AppColors.textSecondary, fontSize: 13),
                  ),
                  const SizedBox(height: 14),
                  if (_selectedFilename != null)
                    Padding(
                      padding: const EdgeInsets.only(bottom: 10),
                      child: Text(
                        'Selected: $_selectedFilename',
                        style: const TextStyle(fontWeight: FontWeight.w600),
                      ),
                    ),
                  ElevatedButton.icon(
                    onPressed: busy ? null : _pickAndUpload,
                    icon: const Icon(Icons.picture_as_pdf),
                    label: Text(
                      resumeProv.isUploading
                          ? 'Uploading & Extracting...'
                          : resumeProv.isAnalyzing
                              ? 'AI Extracting Skills...'
                              : 'Choose PDF / DOCX File',
                    ),
                  ),
                  if (busy) ...[
                    const SizedBox(height: 14),
                    const LinearProgressIndicator(),
                  ],
                ],
              ),
            ),
            SectionCard(
              title: 'Or Paste Resume Text',
              icon: Icons.notes,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  TextField(
                    controller: _textCtrl,
                    maxLines: 8,
                    decoration: const InputDecoration(
                      hintText: 'Paste your resume content here (min 50 characters)...',
                    ),
                  ),
                  const SizedBox(height: 12),
                  OutlinedButton.icon(
                    onPressed: busy ? null : _analyzeText,
                    icon: const Icon(Icons.psychology),
                    label: const Text('Analyze Pasted Text'),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}
