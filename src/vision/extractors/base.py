from abc import ABC, abstractmethod

class BaseExtractor(ABC):
    """Base class for all talisman component extractors."""
    
    @abstractmethod
    def extract(self, frame, config, **kwargs):
        """Extracts specific information from the given frame."""
        pass
