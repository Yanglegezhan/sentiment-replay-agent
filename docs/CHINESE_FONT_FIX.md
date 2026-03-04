# 中文字体显示问题修复说明

## 问题描述

在图表生成过程中，matplotlib显示警告信息，提示无法找到中文字体的字形（glyphs），导致使用Arial字体替代，中文可能无法正确显示。

## 根本原因

问题的根本原因是**字体设置的顺序**：
1. 在初始化时先设置了中文字体
2. 然后调用了`seaborn.set_style()`和`seaborn.set_context()`
3. **seaborn会重置matplotlib的字体设置**，导致之前设置的中文字体失效

## 解决方案

调整字体设置的顺序，确保在seaborn设置之后再配置中文字体：

```python
def __init__(self, figsize: tuple = (16, 10), dpi: int = 100):
    """初始化图表生成器"""
    self.figsize = figsize
    self.dpi = dpi
    
    # 先设置seaborn样式
    sns.set_style("whitegrid")
    sns.set_context("notebook", font_scale=1.2)
    
    # 然后设置中文字体支持（必须在seaborn之后）
    self._setup_chinese_font()
```

## 字体检测逻辑

实现了跨平台的中文字体检测：

### Windows系统
- Microsoft YaHei (微软雅黑) - 首选
- SimHei (黑体)
- SimSun (宋体)
- KaiTi (楷体)
- FangSong (仿宋)

### macOS系统
- PingFang SC (苹方-简) - 首选
- Heiti SC (黑体-简)
- STHeiti (华文黑体)
- Arial Unicode MS

### Linux系统
- WenQuanYi Micro Hei (文泉驿微米黑) - 首选
- WenQuanYi Zen Hei (文泉驿正黑)
- Noto Sans CJK SC (思源黑体)
- Droid Sans Fallback

## 验证结果

### 测试1: 字体检测
```bash
python test_font_detection.py
```
结果：✓ 成功检测到 Microsoft YaHei 字体

### 测试2: 图表生成示例
```bash
python examples/example_chart_generator.py
```
结果：✓ 所有5个示例成功生成，无字体警告

### 测试3: 单元测试
```bash
python -m pytest tests/test_chart_generator.py -v
```
结果：✓ 8个测试全部通过

### 测试4: 中文显示验证
```bash
python verify_chinese_display.py
```
结果：
- 警告总数: 0
- 字体相关警告: 0
- ✓ 没有字体相关警告！中文应该可以正确显示。

## 关键代码

```python
def _setup_chinese_font(self):
    """设置中文字体支持"""
    import platform
    from matplotlib.font_manager import FontProperties, findfont
    
    # 根据操作系统选择字体列表
    system = platform.system()
    if system == 'Windows':
        font_list = ['Microsoft YaHei', 'SimHei', 'SimSun', 'KaiTi', 'FangSong']
    elif system == 'Darwin':
        font_list = ['PingFang SC', 'Heiti SC', 'STHeiti', 'Arial Unicode MS']
    else:
        font_list = ['WenQuanYi Micro Hei', 'WenQuanYi Zen Hei', 'Noto Sans CJK SC']
    
    # 查找可用字体
    available_font = None
    for font_name in font_list:
        try:
            font_path = findfont(FontProperties(family=font_name))
            if font_path and 'DejaVu' not in font_path and 'ttf' in font_path.lower():
                available_font = font_name
                break
        except:
            continue
    
    # 设置字体
    if available_font:
        plt.rcParams['font.sans-serif'] = [available_font, 'DejaVu Sans']
        plt.rcParams['font.family'] = 'sans-serif'
        self.chinese_font = available_font
    
    # 解决负号显示问题
    plt.rcParams['axes.unicode_minus'] = False
```

## 注意事项

1. **顺序很重要**：必须在seaborn设置之后配置字体
2. **字体验证**：使用`findfont()`验证字体是否真正可用
3. **跨平台支持**：根据操作系统选择合适的字体列表
4. **降级处理**：如果找不到中文字体，会显示警告信息并提供安装建议

## 相关文件

- `src/sentiment/chart_generator.py` - 主实现文件
- `test_font_detection.py` - 字体检测测试脚本
- `verify_chinese_display.py` - 中文显示验证脚本
- `examples/example_chart_generator.py` - 使用示例
- `tests/test_chart_generator.py` - 单元测试

## 总结

通过调整字体设置的顺序（seaborn之后设置字体），成功解决了中文字体显示问题。所有测试通过，无字体相关警告。
