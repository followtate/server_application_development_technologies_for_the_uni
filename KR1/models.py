from pydantic import BaseModel, Field, field_validator

BAD_WORDS = ["кринж", "рофл", "вайб"] 

class Feedback(BaseModel):
    name: str = Field(min_length=2, max_length=20)
    message: str = Field(min_length=5)

    @field_validator('message')
    @classmethod
    def check_bad_words(cls, value: str):
        lower_message = value.lower()
        for word in BAD_WORDS:
            if word in lower_message:
                raise ValueError(f"Сообщение содержит недопустимое слово: {word}")
        
        return value