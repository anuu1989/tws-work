# Whisper AI Frontend

A React-based frontend application for the Whisper AI call center platform. Built with TypeScript, React 19, and Vite for optimal performance and developer experience.

## Tech Stack

- **Framework**: React 19 with TypeScript
- **Build Tool**: Vite 7
- **State Management**: Redux Toolkit
- **Styling**: Tailwind CSS 4
- **UI Components**: Radix UI primitives, custom BaseComponents
- **WebSocket**: Native WebSocket API for real-time communication
- **Voice SDK**: Twilio Voice SDK for call handling
- **Testing**: Vitest with React Testing Library

## Setup

### Prerequisites

- **Node.js**: v20 or higher
- **npm**: v10 or higher (comes with Node.js)

### Installation

1. **Install dependencies**:

   ```bash
   npm install
   ```

2. **Configure environment variables**:

   ```bash
   cp env.example .env
   ```

   Edit `.env` if needed (defaults usually work for local development):

   ```env
   VITE_BACKEND_URL=http://localhost:8000
   ```

3. **Start development server**:

   ```bash
   npm run dev
   ```

   The application will be available at `http://localhost:5174`

## Development

### Development Workflow

1. **Component Development**:

   - Create components in `src/components/`
   - Use BaseComponents for consistent UI primitives
   - Follow TypeScript types for props

2. **State Management**:

   - Use Redux Toolkit slices in `src/store/slices/`
   - Access state via `useAppSelector` hook
   - Dispatch actions via `useAppDispatch` hook

3. **API Integration**:

   - WebSocket connections via `src/services/websocket.ts`
   - Twilio Voice via `src/services/twilioVoice.ts`

4. **Styling**:
   - Use Tailwind CSS utility classes
   - Custom animations in `src/styles/animations.css`
   - Component-specific styles can be co-located

## Key Features

### Real-Time Communication

- WebSocket connection for live transcription updates
- Real-time call status updates
- Speaker activity notifications

### Call Management

- Incoming call modal with customer information
- Live transcript interface with speaker identification
- Call status panel with controls

### AI-Powered Insights

- **AISuggestions**: Compliance questions for agents
- **AIKeywordIdentification**: Detected keywords display
- **SentimentAnalysis**: Real-time sentiment tracking
- **SuggestedActions**: Recommended actions from LLM
- **FeesHistory**: Billing history visualization

### Domain Support

- Banking domain (default)
- Public sector domain
- Domain-specific UI customization

## Testing

### Run Tests

```bash
npm test              # Watch mode
npm run test:ci       # CI mode with coverage
npm run test:simple   # Quick test run
```

### Test Structure

- Component tests in `src/components/**/*.test.tsx`
- Store tests in `src/store/slices/**/*.test.ts`
- Utility tests in `src/**/*.test.ts`

### Writing Tests

- Use Vitest and React Testing Library
- Test user interactions and component behavior
- Mock WebSocket and API calls

## Building for Production

### Build

```bash
npm run build
```

This creates an optimized production build in the `dist/` directory.

### Docker Build

```bash
docker build -t whisper-ai-frontend .
```

The Dockerfile uses Nginx to serve the production build.

## Key Dependencies

### Core

- `react` & `react-dom`: UI framework
- `typescript`: Type safety
- `vite`: Build tool and dev server

### State & Routing

- `@reduxjs/toolkit`: State management
- `react-redux`: React bindings for Redux
- `react-router-dom`: Client-side routing

### UI & Styling

- `tailwindcss`: Utility-first CSS framework
- `@radix-ui/react-dialog`: Accessible dialog component
- `lucide-react`: Icon library

### Communication

- `@twilio/voice-sdk`: Twilio Voice SDK

## 🔧 Configuration

### TypeScript

- Configuration in `tsconfig.json`
- Strict type checking enabled
- Path aliases configured (`@/` maps to `src/`)

### Vite

- Configuration in `vite.config.ts`
- React plugin for Fast Refresh
- Path alias resolution

### Tailwind CSS

- Configuration in `tailwind.config.js`
- Custom theme and utilities
- PostCSS for processing

### WebSocket Connection Issues

- Ensure backend is running on the configured URL
- Check CORS settings in backend
- Verify WebSocket endpoint is accessible
