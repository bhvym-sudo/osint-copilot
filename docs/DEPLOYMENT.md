# Deployment

## Streamlit-compatible hosting

1. Push this folder to a public GitHub repository.
2. Create a new Streamlit app using `streamlit_app.py` as the entry point.
3. Add these as private secrets in the host, not in GitHub:

```toml
OPENAI_API_KEY = "your-key"
OPENAI_MODEL = "gpt-6.2-sol"
```

4. Deploy and test both modes:
   - `example.com` with **Reproducible demo** enabled.
   - A permitted public domain with live mode enabled.
5. Test the URL in an incognito window.

The app still produces a deterministic evidence report when AI synthesis is disabled or
the model API fails. Do not describe the AI module as fully working until a real API run
has completed successfully.

