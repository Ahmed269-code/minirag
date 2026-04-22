import os
from string import Template

class TemplateParser:
    def __init__(self, language: str=None, default_language: str = 'en'):

        self.current_path = os.path.dirname(os.path.abspath(__file__))
        self.default_language = default_language
        self.language = None

        self.set_language(language)

    def set_language(self, language: str):
        if not language:
            self.language = self.default_language
            return
        

        language_path = os.path.join(self.current_path, "locales", language)

        if os.path.exists(language_path):
            self.language = language
        else:
            self.language = self.default_language

    def get(self, group: str, key: str, vars: dict = None) -> str:
        
        if not group or not key:
            raise ValueError("Group and key must be provided")
        
        group_path = os.path.join(self.current_path, "locales", self.language, f"{group}.py")
        target_lang = self.language

        if not os.path.exists(group_path):
            # fallback to default language
            target_lang = self.default_language
            group_path = os.path.join(self.current_path, "locales", target_lang, f"{group}.py")

        if not os.path.exists(group_path):
            raise FileNotFoundError(f"Group '{group}' not found for language '{self.language}' or default language '{self.default_language}'")

        # import the group as a module
        #في العادي إحنا بنكتب import x في أول الملف. لكن لأننا مش عارفين اليوزر هيطلب إيه (عربي ولا انجليزي ولا ملف اسمه إيه)، بنستخدم دالة __import__ عشان نخلي بايثون يعمل استيراد للملف في لحظة التشغيل (Runtime) بناءً على النص اللي كاتبينه.

        module = __import__(f"src.stores.llm.templates.locales.{target_lang}.{group}", fromlist=[key])

        if not module or not hasattr(module, key):
            raise AttributeError(f"Key '{key}' not found in group '{group}' for language '{self.language}' or default language '{self.default_language}'")
        
        key_attribute = getattr(module, key)

        if isinstance(key_attribute, Template):
            return key_attribute.safe_substitute(vars or {})

        return str(key_attribute)

        
            
