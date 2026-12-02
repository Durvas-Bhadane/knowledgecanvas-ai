from pydantic import BaseModel, EmailStr, Field, ConfigDict

class Input(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)

class Register(Input):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)

class Login(Input):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

class KB(Input):
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(default='', max_length=4000)

class KBUpdate(Input):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=4000)

class Search(Input):
    knowledge_base_id: str
    query: str = Field(min_length=1, max_length=12000)
    top_k: int = Field(default=5, ge=1, le=20)

class Prompt(Input):
    prompt: str = Field(min_length=1, max_length=12000)
    knowledge_base_id: str | None = None
    rag: bool = False

class Generate(Prompt):
    preview_id: str | None = None
    enhance: bool = False
    enhanced_prompt: str | None = Field(default=None, min_length=1, max_length=12000)
    provider: str | None = None
    model: str | None = None
    configuration: dict = Field(default_factory=dict)
    transcribed_text: str | None = Field(default=None, max_length=12000)

class Profile(Input):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    preferences: dict | None = None

class Password(Input):
    current_password: str
    new_password: str = Field(min_length=10, max_length=128)

class Evaluation(Input):
    prompt: str = Field(min_length=1, max_length=12000)
    knowledge_base_id: str
    configuration: dict = Field(default_factory=dict)

class Ratings(Input):
    ratings: dict[str, dict[str, int]]

class AdminUser(Input):
    is_active: bool
