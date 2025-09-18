import sys
import os
import re
import configparser
from PIL import Image, ImageDraw, ImageFont

# 读取配置文件
try:
    SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
except NameError:
    SCRIPT_DIR = os.getcwd()

config = configparser.ConfigParser()
config_path = os.path.join(SCRIPT_DIR, "config.ini")

if not os.path.exists(config_path):
    print("错误：未找到 config.ini 配置文件！")
    print("将使用默认配置继续运行。")
    DEFAULT_CONFIG = """
[settings]
font = zpix.ttf
font_size = 12
line_spacing = 2
output_dir = output
color = #FFFFFF
letter_spacing = 1
padding = 5

# -- 新增描边功能配置 --
outline_enabled = true
outline_color = #000000
"""
    config.read_string(DEFAULT_CONFIG)
else:
    config.read(config_path, encoding="utf-8")

# --- 读取常规配置 ---
FONT_PATH = os.path.join(SCRIPT_DIR, config["settings"]["font"])
FONT_SIZE = config.getint("settings", "font_size")
LINE_SPACING = config.getint("settings", "line_spacing")
OUTPUT_DIR = os.path.join(SCRIPT_DIR, config["settings"]["output_dir"])
LETTER_SPACING = config.getint("settings", "letter_spacing", fallback=0)
PADDING = config.getint("settings", "padding", fallback=5)
DEFAULT_COLOR_HEX = config["settings"]["color"].lstrip("#")
DEFAULT_COLOR = tuple(int(DEFAULT_COLOR_HEX[i:i+2], 16) for i in (0, 2, 4))

# --- 读取描边配置 ---
OUTLINE_ENABLED = config.getboolean("settings", "outline_enabled", fallback=False)
OUTLINE_COLOR_HEX = config.get("settings", "outline_color", fallback="#000000").lstrip("#")
OUTLINE_COLOR = tuple(int(OUTLINE_COLOR_HEX[i:i+2], 16) for i in (0, 2, 4))


# 正则匹配颜色标签
COLOR_PATTERN = re.compile(r'\[c/([0-9a-fA-F]{6}):(.*?)\]')

def hex_to_rgb(hex_color):
    """十六进制颜色转RGB"""
    hex_color = hex_color.lstrip('#')
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))

def parse_colored_text(text):
    """解析带颜色代码的文本，返回 (color, char) 列表"""
    parsed_parts = []
    last_pos = 0

    for match in COLOR_PATTERN.finditer(text):
        if match.start() > last_pos:
            plain_text = text[last_pos:match.start()]
            for char in plain_text:
                parsed_parts.append((DEFAULT_COLOR, char))

        hex_color = match.group(1)
        content = match.group(2)
        color = hex_to_rgb(hex_color)
        for char in content:
            parsed_parts.append((color, char))

        last_pos = match.end()

    if last_pos < len(text):
        plain_text = text[last_pos:]
        for char in plain_text:
            parsed_parts.append((DEFAULT_COLOR, char))

    return parsed_parts

# 主函数：生成图片 (已添加描边功能)
def create_pixel_text(text_lines, font_path, font_size, default_color, output_filename):
    """
    根据文本行生成带可选描边的像素完美文字图片。
    """
    try:
        if not os.path.exists(font_path):
            print(f"错误：未找到字体文件 '{font_path}'")
            return
        font = ImageFont.truetype(font_path, font_size)
    except Exception as e:
        print(f"字体加载错误: {e}")
        return

    ascent, descent = font.getmetrics()
    line_height = ascent + descent
    parsed_lines = [parse_colored_text(line) for line in text_lines]

    outline_offset = 2 if OUTLINE_ENABLED else 0

    max_width = 0
    for line_parts in parsed_lines:
        if not line_parts:
            continue
        line_width = sum(int(font.getlength(char)) for _, char in line_parts)
        if len(line_parts) > 1:
            line_width += LETTER_SPACING * (len(line_parts) - 1)
        max_width = max(max_width, line_width)

    total_height = (line_height * len(text_lines))
    if len(text_lines) > 1:
        total_height += (LINE_SPACING * (len(text_lines) - 1))
    
    # 调整画布尺寸以容纳描边和留白
    final_width = max_width + PADDING * 2 + outline_offset
    final_height = total_height + PADDING * 2 + outline_offset
    
    final_image = Image.new('RGBA', (final_width, final_height), (0, 0, 0, 0))
    
    # 调整起始基线和X偏移，为左上角的描边留出空间
    y_baseline = PADDING + ascent + (1 if OUTLINE_ENABLED else 0)
    start_x = PADDING + (1 if OUTLINE_ENABLED else 0)


    for line_parts in parsed_lines:
        x_offset = start_x
        for color, char in line_parts:
            try:
                bbox = font.getbbox(char)
            except AttributeError:
                bbox = font.getmask(char).getbbox()
                
            if not bbox:
                x_offset += font.getlength(char) + LETTER_SPACING
                continue
            
            char_width = bbox[2] - bbox[0]
            char_height = bbox[3] - bbox[1]

            if char_width == 0 or char_height == 0:
                x_offset += font.getlength(char) + LETTER_SPACING
                continue

            char_mask = Image.new('1', (char_width, char_height), 0)
            mask_draw = ImageDraw.Draw(char_mask)
            mask_draw.text((-bbox[0], -bbox[1]), char, font=font, fill=1)
            
            # 绘制描边和文字
            paste_x = int(x_offset + bbox[0])
            paste_y = int(y_baseline + bbox[1])
            
            # 绘制描边层
            if OUTLINE_ENABLED:
                outline_img = Image.new("RGBA", (char_width, char_height), OUTLINE_COLOR + (255,))
                # 在8个方向上偏移1像素进行粘贴，形成描边
                for dx in [-1, 0, 1]:
                    for dy in [-1, 0, 1]:
                        if dx == 0 and dy == 0:
                            continue
                        final_image.paste(outline_img, (paste_x + dx, paste_y + dy), char_mask)

            # 绘制文字本体层 (在最上层)
            char_img = Image.new("RGBA", (char_width, char_height), color + (255,))
            final_image.paste(char_img, (paste_x, paste_y), char_mask)

            x_offset += font.getlength(char) + LETTER_SPACING
            
        y_baseline += line_height + LINE_SPACING

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    final_image.save(output_filename)
    print(f"生成成功！图片保存于: {output_filename}")


# 生成安全文件名
def safe_filename(text, max_length=50):
    clean_text = re.sub(r'\[c/[0-9a-fA-F]{6}:(.*?)\]', r'\1', text)
    clean_text = re.sub(r'[\\/:*?"<>|]', "_", clean_text)
    clean_text = clean_text.strip()
    if len(clean_text) > max_length:
        clean_text = clean_text[:max_length]
    if not clean_text:
        clean_text = "output_image"
    return clean_text

# 主入口
if __name__ == "__main__":
    if len(sys.argv) > 1:
        input_filepath = sys.argv[1]
        if not os.path.exists(input_filepath):
            print(f"错误：找不到输入文件 {input_filepath}")
            sys.exit(1)

        with open(input_filepath, 'r', encoding='utf-8') as f:
            lines = [line.strip() for line in f.readlines() if line.strip()]

        if not lines:
            print("错误：输入文件内容为空！")
            sys.exit(1)

        filename_text = safe_filename(lines[0])
        output_file_name = f"像素文字_{filename_text}.png"
        output_file_path = os.path.join(OUTPUT_DIR, output_file_name)

        create_pixel_text(lines, FONT_PATH, FONT_SIZE, DEFAULT_COLOR, output_file_path)
    else:
        print("用法: python your_script_name.py <输入文本文件路径>")
        print("\n正在生成一个示例文本图片 '像素文字_temp_text.png'...")
        
        temp_text_lines = [
            "这是[c/ff0000:像素风]测试！",
            "This is a test of Zpix font.",
            "12345, ABCDE"
        ]
        
        output_file_name = "像素文字_temp_text.png"
        output_file_path = os.path.join(OUTPUT_DIR, output_file_name)
        
        if os.path.exists(FONT_PATH):
            create_pixel_text(temp_text_lines, FONT_PATH, FONT_SIZE, DEFAULT_COLOR, output_file_path)
        else:
            print(f"错误：无法在 '{FONT_PATH}' 找到字体文件。请确保 zpix.ttf 和脚本在同一目录，并且 config.ini 配置正确。")