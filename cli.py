# cli.py - Command-line interface following SRP
import json
from rag_engine import RAGEngine
from security import InputSecurity, OutputSecurity, RateLimiter
from logging_utils import StructuredLogger
from metrics import MetricsTracker
from clients import AzureClients

class ChatbotCLI:
    """Command-line interface for the PDF RAG chatbot."""
    
    def __init__(self):
        self.clients = AzureClients()
        self.rag_engine = RAGEngine(self.clients)
        self.input_security = InputSecurity()
        self.output_security = OutputSecurity()
        self.rate_limiter = RateLimiter()
        self.logger = StructuredLogger('chatbot_security.jsonl')
        self.metrics = MetricsTracker()
    
    def log_interaction(self, user_input: str, response: str, error: str = None, 
                       response_time: float = 0, sensitive_detected: bool = False, 
                       tokens_used: int = 0) -> None:
        """Log interaction details."""
        if error:
            self.logger.log("WARNING", "security_violation", 
                          input_length=len(user_input), 
                          error=error, 
                          input_preview=user_input[:100],
                          response_time=response_time)
        else:
            self.logger.log("INFO", "query_processed", 
                          input_length=len(user_input), 
                          response_length=len(response), 
                          response_time=response_time, 
                          sensitive_detected=sensitive_detected,
                          tokens_used=tokens_used)
    
    def ask_question(self, question: str) -> str:
        """Process a user question with full security pipeline."""
        import time
        start_time = time.time()
        
        try:
            # Sanitize input
            sanitized_question = self.input_security.sanitize_input(question)
            
            # Check rate limit
            self.rate_limiter.check_rate_limit()
            
            # Retrieve context
            context = self.rag_engine.retrieve_chunks(sanitized_question)
            context = context[:12000]
            
            print("\nRetrieved Context:\n", context)
            
            # Generate answer
            raw_answer, tokens_used = self.rag_engine.generate_answer(sanitized_question, context)
            
            # Filter sensitive information
            filtered_answer = self.output_security.filter_sensitive_output(raw_answer)
            sensitive_detected = raw_answer != filtered_answer
            
            response_time = time.time() - start_time
            
            # Update metrics
            self.metrics.update_metrics(True, response_time, sensitive_detected, tokens_used)
            
            # Log interaction
            self.log_interaction(sanitized_question, filtered_answer, 
                               response_time=response_time, 
                               sensitive_detected=sensitive_detected, 
                               tokens_used=tokens_used)
            
            return filtered_answer
        
        except ValueError as e:
            response_time = time.time() - start_time
            error_msg = str(e)
            rate_limit_hit = "Rate limit" in error_msg
            injection_blocked = "FILTERED" in question or len(sanitized_question) < len(question) if 'sanitized_question' in locals() else False
            self.metrics.update_metrics(False, response_time, rate_limit_hit=rate_limit_hit, 
                                      injection_blocked=injection_blocked)
            self.log_interaction(question, "", error=error_msg, response_time=response_time)
            return f"Security Error: {error_msg}"
        except Exception as e:
            response_time = time.time() - start_time
            self.metrics.update_metrics(False, response_time, model_error=True)
            error_msg = f"Unexpected error: {str(e)}"
            self.log_interaction(question, "", error=error_msg, response_time=response_time)
            return "An error occurred. Please try again."
    
    def run(self) -> None:
        """Run the interactive CLI."""
        print("PDF Chatbot (type 'exit' to quit, 'metrics' for security metrics)")
        while True:
            q = input("\nAsk: ")
            if q.lower() in ["exit", "quit"]:
                break
            elif q.lower() == "metrics":
                print("Security Metrics:", json.dumps(self.metrics.get_metrics(), indent=2))
                continue
            print("\nAnswer:", self.ask_question(q))