# main.py - Main orchestrator following SRP
# PDF RAG Chatbot with OWASP Top 10 LLM Security Mitigations
# Implements security controls for:
# - LLM01: Prompt Injection
# - LLM02: Insecure Output Handling
# - LLM04: Model DoS
# - LLM06: Sensitive Information Disclosure
# - LLM08: Excessive Agency
# Additional SecOps features: Structured logging, env vars for secrets, monitoring

from cli import ChatbotCLI

if __name__ == "__main__":
    chatbot = ChatbotCLI()
    chatbot.run()
