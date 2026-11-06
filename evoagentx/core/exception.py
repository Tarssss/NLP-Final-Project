class EvoAgentXError(Exception):
    """框架基础异常。"""


class LLMError(EvoAgentXError):
    """模型调用失败。"""


class ToolError(EvoAgentXError):
    """工具执行失败。"""


class HITLRequired(EvoAgentXError):
    """需要人类确认后才能继续。"""


class WorkspaceViolation(EvoAgentXError):
    """越权访问沙箱之外的路径。"""

