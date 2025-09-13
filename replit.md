# Overview

This is a Telegram message forwarding automation system that combines both a bot interface and a userbot functionality. The system allows users to create organized lists of source channels/chats and automatically forward messages from these sources to designated destination channels based on configurable content filters. The project uses Python with the Pyrogram library for Telegram API integration and SQLite for data persistence.

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## Core Architecture Pattern
The system follows a dual-client architecture with separation of concerns:

**Dual Client Setup**: Uses two Pyrogram clients - one as a management bot (bot token-based) for user interaction, and another as a userbot (session-based) for message monitoring and forwarding. This design allows the userbot to monitor messages in real-time while the bot provides a clean interface for configuration.

**Event-Driven Message Processing**: The userbot continuously monitors incoming messages and processes them through a filtering and forwarding pipeline based on pre-configured rules stored in the database.

## Database Design
**SQLite Schema**: Uses a relational database structure with four main tables:
- `list_folders`: Organizes forwarding lists into folders for better management
- `forwarding_lists`: Core configuration entity containing list metadata, folder associations, and notification settings
- `list_sources`: Maps source channels/chats to forwarding lists (many-to-many relationship)
- `list_destinations`: Maps destination channels to forwarding lists (many-to-many relationship)

**Data Relationships**: Implements proper foreign key constraints with cascade deletion to maintain data integrity when lists or folders are deleted.

## Message Processing Pipeline
**Multi-Source Detection**: Analyzes multiple potential source IDs from each message (original chat, sender chat, forwarded from chat) to handle complex forwarding scenarios accurately.

**Content Filtering**: Implements configurable content type filters (text, photo, video, document, audio, voice, sticker, animation) allowing granular control over what content gets forwarded.

**Smart Forwarding**: Preserves message structure and metadata while adding source attribution to forwarded messages.

## User Interface Architecture
**State Management**: Implements a stateful conversation system using global dictionaries to track user interactions across multiple message exchanges.

**Hierarchical Navigation**: Uses breadcrumb-style navigation with inline keyboards to provide intuitive folder and list management.

**Caching Strategy**: Maintains in-memory caches for dialogs and folders to improve performance during chat selection processes.

## Authentication & Authorization
**Owner-Only Access**: Implements strict access control limiting all bot functionality to a single owner ID defined in configuration.

**Session-Based Authentication**: Uses Pyrogram's session management for persistent authentication of both bot and userbot clients.

# External Dependencies

## Telegram API Integration
- **Pyrogram >= 2.0.0**: Primary library for Telegram Bot API and MTProto client functionality
- **TgCrypto**: Provides cryptographic functions required for MTProto protocol implementation
- **Telegram API Credentials**: Requires API_ID, API_HASH from my.telegram.org, BOT_TOKEN from @BotFather, and OWNER_ID for access control

## Data Storage
- **SQLite**: Embedded database for storing forwarding lists, folder structures, source/destination mappings, and configuration data
- **File-Based Sessions**: Pyrogram session files for maintaining authenticated connections (.session files)

## System Dependencies
- **Python 3.7+**: Required for asyncio support and modern Python features
- **asyncio**: For concurrent handling of multiple Telegram clients and message processing
- **logging**: Built-in Python logging for system monitoring and debugging

## Optional Infrastructure
- **Process Management**: Supports background execution with nohup and shell scripts for start/stop operations
- **Linux Environment**: Deployment scripts assume Unix-like environment for process management