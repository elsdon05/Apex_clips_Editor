"""读取和管理模板图"""
import cv2

import settings


def rule_for(name):
    for prefix, rule in settings.RULES.items():
        if name.lower().startswith(prefix):
            return rule
    return settings.DEFAULT_RULE


class TemplateLibrary:
    def __init__(self, language):
        self.language = language
        self.images = {}

    def load(self):
        for path in sorted(settings.TEMPLATE_DIR.glob("*.png")):
            if (self.language != "auto"
                    and not path.stem.lower().endswith(f"_{self.language}")):
                continue
            image = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
            if image is None:
                print(f"读不到，跳过: {path.name}（文件名请只用英文和数字）")
                continue
            if rule_for(path.stem) == settings.DEFAULT_RULE:
                print(f"注意: {path.name} 认不出种类，按默认时间处理")
            self.images[path.stem] = image
        if not self.images:
            raise SystemExit(f"templates 里没有 LANGUAGE = {self.language} 的可用 png")
        print(f"语言: {self.language}，使用模板: {', '.join(self.images)}")
        return self

    def items(self):
        return self.images.items()


def load_templates():
    return TemplateLibrary(settings.LANGUAGE).load()