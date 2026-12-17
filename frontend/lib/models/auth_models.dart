class UserProfile {
  final int id;
  final String email;
  final String fullName;
  final String? preferredLocation;
  final String? experienceLevel;
  final double? yearsOfExperience;
  final bool isActive;
  final String createdAt;

  const UserProfile({
    required this.id,
    required this.email,
    required this.fullName,
    this.preferredLocation,
    this.experienceLevel,
    this.yearsOfExperience,
    this.isActive = true,
    this.createdAt = '',
  });

  factory UserProfile.fromJson(Map<String, dynamic> json) {
    return UserProfile(
      id: (json['id'] as num).toInt(),
      email: json['email'] as String? ?? '',
      fullName: json['full_name'] as String? ?? '',
      preferredLocation: json['preferred_location'] as String?,
      experienceLevel: json['experience_level'] as String?,
      yearsOfExperience: (json['years_of_experience'] as num?)?.toDouble(),
      isActive: json['is_active'] as bool? ?? true,
      createdAt: json['created_at']?.toString() ?? '',
    );
  }
}

class AuthResult {
  final String accessToken;
  final String refreshToken;
  final int expiresIn;
  final UserProfile user;

  const AuthResult({
    required this.accessToken,
    required this.refreshToken,
    required this.expiresIn,
    required this.user,
  });

  factory AuthResult.fromJson(Map<String, dynamic> json) {
    return AuthResult(
      accessToken: json['access_token'] as String,
      refreshToken: json['refresh_token'] as String,
      expiresIn: (json['expires_in'] as num?)?.toInt() ?? 3600,
      user: UserProfile.fromJson(json['user'] as Map<String, dynamic>),
    );
  }
}
