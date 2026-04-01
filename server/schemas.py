from pydantic import BaseModel, Field

class WeatherRequest(BaseModel):
    """
    Defines what the weather tool expects as input.

    Inherits from pydantic.BaseModel for automatic validation.
    """   
    city: str = Field(
        ...,
        description="The target city",
        min_length=1
    )
    
class WeatherResponse(BaseModel):
    """
    Defines the output of the weather tool.

    Inherits from pydantic.BaseModel for consistent response structure.
    """
    city: str
    temperature: float
    unit: str
    condition: str