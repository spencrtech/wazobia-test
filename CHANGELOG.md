# Changelog

## [v1.2.64]
### Updated
- Added explicit message to forgot password.

## [v1.2.63]

### Added

- Enhance course registration validation: check for user in free course list before raising error

## [v1.2.62]

### Updated

- Enhance payment push notification: add user notification for successful payments (persist)

## [v1.2.61]

### Updated

- Staff Invitation Logic Flow

## [v1.2.60]

### Updated

- Fixed Trailing slash attached to password reset token

### Added

- Add UserToken model and related admin functionality for token management

## [v1.2.59]

### Updated

- Update reset password link in ForgotPassword view

## [v1.2.58]

### Updated

- Handles Course Without Category
- Push Notification For Disable Push Notification
- List Categories Can Be Paginated
- Course Default Category

## [v1.2.57]

### Added

- Conditional Cache Based on request

## [v1.2.56]

### Fixed

- Push Notification Payment `Amounts` to `Amount`

## [v1.2.55]

### Added

- New Documents For Sent Files
- Polling Verification For Payment Status

### Updated

- Course Filter Search Method

## [v1.2.54]

### Updated

- Course Rating Serializers TO Include User Details
- Cache Course Data For Faster Response

## [v1.2.53]

### Added

- Fixed Test Error With Database
- Formatted course exams submodule

## [v1.2.52]

### Added

- Total Learners Added TO Course Overview
- Caching to Course List and Minified List

## [v1.2.51]

### Updated

- Updated Faker Generation
- Updated User Profile Photo From Default To None By Default

### Added

- Using CloudFront For Images

## [v1.2.50]

### Updated

- Extended search functionality

## [v1.2.49]

### Updated

- used `total value previous and total value today` as percentage change calculation
  for payments and registration

## [v1.2.48]

### Updated

- Changed User Update Lookup Url Type to UUId

## [v1.2.47]

### Updated

- Updated Payment Overview OutPutField

## [v1.2.46]

### Updated

- Fixed Reference Error

## [v1.2.45]

## Added

- Searching For Users
- User Update to admin dashboard
- Payment Percentage Increase

## [v1.2.44]

### Fixed

- Test Issue With Course

## [v1.2.43]

### Updated

- Free List To Course, To Identify Users That Register For Courses it's free is not checked

## [v1.2.422]

### Fixed

- Course Rating Filter Error

## [v1.2.421]

### Added

- profile_photo to author serializer field

## [v1.2.42]

### Added

- List Course Ratings
- Total Number of Students Enrolled

### Updated

- Course Ratings TO Accept to Optional Review

## [v1.2.41]

## [v1.2.40]

### Updated

- Fixed Percentage Value Serializer

## [v1.2.39]

### Updated

- Free Course

## [v1.2.38]

### Updated

- Enhance CourseProgressManager to calculate progress percentage conditionally

## [v1.2.37]

### Updated

- Updated `percentage` function calculation

## [v1.2.36]

### Updated

- Updated Course Category Field and Course Category Filter
- Updated Payment Checkout To Include Paystack `1.5` Percentage Charge
-

## [v1.2.35]

### Updated

- Updated `generate_email_token` expires value from start up default pass to runtime check

## [v1.2.34]

### Updated

- Updated Forgot password Default From Email

## [v1.2.31]

### Add validation to prevent duplicate course registrations for the same student

## [v1.2.30]

### Updated Mail Display Name

## [v1.2.28]

### Updated

- Push Notification Excluding Allowing Updates

### Added

- Non blocking behavior to send_notification

## [v1.2.27]

### Updated

- RegisterUCourse

## [v1.2.26]

### Updated

- Changed DELETE Security Questions To Get

## [v1.2.25]

### Added

- Security Question Option
- User Deletion
- unread_notification_count

## [v1.2.24]

### Added

- User Notifications
- User allow\_\*updates_email

## [v1.2.22]

### Added

- Course Overview Stats

## [v1.2.21]

## Added

- Is Free Field For Course

## [v1.2.20]

### Added

- Single Custom Certificate For User

## [v1.2.19]

### Updated

- The User List Fields

### Added

- New Field The User List Course Registration Progress

## [v1.2.18]

### Updated

- Updated From Thread Send Mail To Celery Task Queue

## [v1.2.17]

### Fixed

- Updated Modify Course Progres

## [v1.2.16]

### Added

- Task That Automatically Fails Task When It does not receive an events

## [v1.2.15]

### Added

- New Endpoint To Retrieve Course Progress
- Celery Results Added To APP

## [v1.2.13]

### Updated

- Removed Sudo From Docker File

## [v1.2.12]

### Fixed

- Added celery beat in file and updated docker file

## [v1.2.11]

### Added

- Celery Is Now Include In The Installed Apps
- Old Learners File For Migrations

## [v1.2.10]

### Updated

- Course Rating Calculation Uses Database Avg Functions
- feeds comments includes created_at and updated_at

## [v1.2.9]

### Updated

- Course Ratings Updates on post requests

## [v1.2.8]

### Added

- AWS Now Allows Public Read and No more Querystring auth

## [v1.2.7]

### Added

- Turned off debug mode for production settings

## [v1.2.6]

### Added

- String Representation For Course Progress.

## [v1.2.5]

### Added

- Debug to False

## [v1.2.4]

### Added

- Determine Debug mode from environment

## [v1.2.3]

### Added

- Added sentry integration to production settings
- Updated the csrf allowed origin host

## [1.2.1]

### Added

- Payment Webhooks Handles No Body Request
- Cors For Localhost

## [1.2.0]

### Added

- Test Local and Domain Name Configuration

## [1.1.33]

### Added

- Configuration For Production Settings

## [1.1.32]

### Added

- Wazobia Academy Https Domain To Allowed Origin

## [1.1.31]

### Added

- Minified Courses Now Allows Courses To Be Assesed without authentication

## [1.1.30]

## [1.1.29]

## [1.1.28]

### Fixed

- Fixed Test Issue For Course Registration

## [1.1.27]

### Fixed

- Fixed Test Issue For Course Registration

## [1.1.26] - 2025-05-07

### Fixed

- Course registration test.
- Course progress is no longer created if payment is passed to the registration endpoint.
- User profile photo error when replacing images.

### Added

- Course Register endpoint now allows users to register for free courses (courses with zero price).
- Published courses with existing registrations cannot be drafted again.

---

## [1.1.25] - 2025-05-07

### Fixed

- User profile image replacement signals.

---

## [1.1.23] - 2025-05-07

### Added

- User profile now replaces images on S3.

---

## [1.1.20] - 2025-05-07

### Added

- Migration command for production.

---

## [1.1.18] - 2025-05-07

### Changed

- `init_app` command.
