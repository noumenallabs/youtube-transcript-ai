# Transcription Backends Guide

This application supports multiple Whisper backends to work on different platforms and use cases.

## Quick Comparison

| Backend | Platform | Cost | Speed | Setup Difficulty | Best For |
|---------|----------|------|-------|------------------|----------|
| **MLX** | Apple Silicon only | FREE | ⚡⚡⚡⚡⚡ (10-20x RT) | Easy | Mac users (M1/M2/M3) |
| **Groq** | All platforms | FREE tier | ⚡⚡⚡⚡ (Very Fast) | Very Easy | Everyone, great free tier |
| **OpenAI** | All platforms | $0.006/min | ⚡⚡⚡ (Fast) | Very Easy | Production, reliability |
| **Local** | All platforms | FREE | ⚡ (2x RT on CPU) | Medium | Privacy, offline |

*RT = Real-time (e.g., 10x RT means a 60-minute video takes 6 minutes to transcribe)*

## Backend Details

### 1. MLX (Recommended for Apple Silicon)

**Pros:**
- ✅ FREE - Runs entirely on your Mac
- ✅ FASTEST - Optimized for Apple Silicon GPU
- ✅ No API key needed
- ✅ Works offline
- ✅ Unlimited usage

**Cons:**
- ❌ Apple Silicon only (M1/M2/M3/M4)
- ❌ Requires ~2GB RAM per transcription

**Installation:**
```bash
pip install mlx mlx-whisper
```

**Configuration (.env):**
```env
WHISPER_BACKEND=mlx
WHISPER_MODEL=mlx-community/whisper-large-v3-turbo
```

**Performance:**
- 1-hour video: ~3-6 minutes
- Processing speed: 10-20x real-time

---

### 2. Groq (Recommended for Non-Mac Users)

**Pros:**
- ✅ FREE tier (generous limits)
- ✅ VERY FAST - Cloud processing
- ✅ Works on any platform
- ✅ Easy setup
- ✅ Uses Whisper Large v3 Turbo

**Cons:**
- ❌ Requires internet connection
- ❌ Free tier has rate limits
- ❌ Requires API key

**Free Tier Limits:**
- 14,400 requests/day
- ~30 requests/minute
- More than enough for most users!

**Installation:**
```bash
pip install groq
```

**Get API Key:**
1. Visit https://console.groq.com
2. Sign up (free)
3. Create API key
4. No credit card required for free tier!

**Configuration (.env):**
```env
WHISPER_BACKEND=groq
GROQ_API_KEY=your-groq-api-key-here
```

**Performance:**
- 1-hour video: ~5-10 minutes
- Processing speed: 6-12x real-time

---

### 3. OpenAI (Best for Production)

**Pros:**
- ✅ Most reliable
- ✅ Works on any platform
- ✅ Fast cloud processing
- ✅ Best support
- ✅ High rate limits

**Cons:**
- ❌ PAID service
- ❌ Requires internet connection
- ❌ Costs $0.006/minute of audio

**Cost Example:**
- 10-minute video: $0.06
- 1-hour video: $0.36
- 100 hours: $36

**Installation:**
```bash
pip install openai
```

**Get API Key:**
1. Visit https://platform.openai.com
2. Create account
3. Add payment method (required)
4. Generate API key

**Configuration (.env):**
```env
WHISPER_BACKEND=openai
OPENAI_API_KEY=your-openai-api-key-here
```

**Performance:**
- 1-hour video: ~8-12 minutes
- Processing speed: 5-7x real-time

---

### 4. Local Whisper (Best for Privacy)

**Pros:**
- ✅ FREE - Runs on your hardware
- ✅ Works on any platform (CPU/CUDA)
- ✅ Complete privacy (offline)
- ✅ No API limits
- ✅ No API key needed

**Cons:**
- ❌ SLOW on CPU (~2x real-time)
- ❌ Requires powerful hardware for good speed
- ❌ High RAM usage (~4-8GB)
- ❌ Needs ~3GB disk space for model

**Installation:**
```bash
# CPU only
pip install openai-whisper

# With CUDA GPU support (Linux/Windows)
pip install openai-whisper torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

**Configuration (.env):**
```env
WHISPER_BACKEND=local
WHISPER_MODEL=large-v3-turbo
```

**Performance:**
- CPU: 1-hour video = ~30-120 minutes (depends on CPU)
- GPU (CUDA): 1-hour video = ~5-15 minutes
- Processing speed: 0.5-2x real-time on CPU, 4-12x on GPU

---

## How to Choose

### I have Apple Silicon Mac (M1/M2/M3)
→ **Use MLX** - It's the fastest and free!

### I don't have Mac but want FREE
→ **Use Groq** - Free tier is generous and fast

### I need maximum reliability for production
→ **Use OpenAI** - Most reliable, worth the cost

### I need privacy/offline capability
→ **Use Local** - Runs entirely on your machine

### I have CUDA GPU
→ **Use Local** with CUDA - Fast and free!

---

## Switching Backends

You can easily switch between backends:

1. Install the required package
2. Edit `.env` file
3. Set `WHISPER_BACKEND=` to your choice
4. Add API key if needed
5. Run the app

Example switching from MLX to Groq:
```bash
# Install Groq
pip install groq

# Edit .env
WHISPER_BACKEND=groq
GROQ_API_KEY=your-key-here

# Run
python main.py transcribe "playlist-url"
```

---

## Troubleshooting

### "Backend not found" error
→ Install the required package for that backend

### "API key not set" error
→ Add the API key to `.env` file

### MLX not available on my Mac
→ You need Apple Silicon (M1/M2/M3). Use Groq instead.

### Local Whisper too slow
→ Use Groq (free) or OpenAI (paid) for faster cloud processing

### Rate limit errors on free tiers
→ Wait a bit or upgrade to paid tier

---

## Advanced: Custom Models

You can use custom models with each backend:

**MLX:**
```env
WHISPER_MODEL=mlx-community/whisper-large-v3
```

**OpenAI:**
- Only supports `whisper-1` (cannot change)

**Groq:**
```env
WHISPER_MODEL=whisper-large-v3-turbo
```

**Local:**
```env
WHISPER_MODEL=large-v3  # Options: tiny, base, small, medium, large, large-v3-turbo
```

---

## Performance Tips

1. **Use v3-turbo models** when available (faster, similar quality)
2. **MLX is fastest** for Mac users
3. **Groq is best free option** for non-Mac users
4. **Batch processing**: All backends work one-at-a-time for stability
5. **Internet**: Cloud backends (Groq, OpenAI) need stable connection

---

## Cost Comparison (for 100 hours of video)

| Backend | Cost | Time | Best Value |
|---------|------|------|-----------|
| MLX | $0 (FREE) | ~5-10 hours | ⭐⭐⭐⭐⭐ |
| Groq | $0 (FREE tier) | ~8-16 hours | ⭐⭐⭐⭐⭐ |
| OpenAI | ~$36 | ~12-20 hours | ⭐⭐⭐ |
| Local (CPU) | $0 (FREE) | ~50-200 hours | ⭐⭐ |
| Local (GPU) | $0 (FREE) | ~8-25 hours | ⭐⭐⭐⭐ |
