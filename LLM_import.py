from llama_cpp import Llama
from huggingface_hub import hf_hub_download
import os

def load_llm_model():
    """
    Download and load the LLM model from Hugging Face.
    Optimized for Apple Silicon (M4) GPU acceleration.
    Returns a Llama instance ready for inference.
    """
    try:
        print("🚀 Loading LLM with GPU acceleration (Apple M4 Metal)...")
        
        # Download model from Hugging Face if not already present
        model_path = hf_hub_download(
            repo_id="BasedAGI/BlackSheep-Llama3.2-3B-i1-GGUF",
            filename="blacksheep-llama3.2-3b-i1-IQ2_S.gguf",
            cache_dir=os.path.join(os.path.expanduser("~"), ".cache", "huggingface")
        )
        
        # Load the model with GPU acceleration
        # M4 chip has excellent GPU - offload all layers to GPU for max performance
        llm = Llama(
            model_path=model_path,
            n_ctx=4096,  # Larger context window (M4 can handle it!)
            n_gpu_layers=-1,  # -1 = offload ALL layers to GPU (Metal)
            n_threads=1,  # Minimal CPU threads since GPU does the work
            use_mlock=True,  # Keep model in RAM for faster access
            verbose=True  # Show GPU usage info
        )
        
        print("✅ LLM loaded successfully on GPU!")
        
        return llm
    except Exception as e:
        print(f"❌ Error loading model: {e}")
        print("⚠️  Falling back to CPU mode...")
        # Fallback to CPU if GPU fails
        try:
            llm = Llama(
                model_path=model_path,
                n_ctx=2048,
                n_threads=4,
                verbose=False
            )
            print("✅ LLM loaded on CPU (fallback mode)")
            return llm
        except Exception as e2:
            print(f"❌ CPU fallback also failed: {e2}")
            raise

# Initialize the model (lazy loading - only loads when imported)
llm = None

def get_llm():
    """Get or initialize the LLM model."""
    global llm
    if llm is None:
        llm = load_llm_model()
    return llm

def generate_text(prompt, max_tokens=256, temperature=0.7, stop=None):
    """
    Generate text using the loaded LLM.
    
    Args:
        prompt: Input text prompt
        max_tokens: Maximum tokens to generate
        temperature: Sampling temperature (0.0-1.0, lower = more deterministic)
        stop: List of stop sequences
    
    Returns:
        Generated text string
    """
    model = get_llm()
    response = model(
        prompt,
        max_tokens=max_tokens,
        temperature=temperature,
        stop=stop,
        echo=False
    )
    return response['choices'][0]['text'].strip()

# Example usage:
# llm_instance = get_llm()
# result = generate_text("Describe what this dataset contains: columns=['name', 'age', 'city']")
