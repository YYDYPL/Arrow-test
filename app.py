import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageTk

import db
from model_client import call_model

PREVIEW_SIZE = (400, 300)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("箭头编号识别测试工具")
        self.resizable(True, True)
        db.init_db()
        self._image_path = ""
        self._raw_output = ""
        self._parsed_number = ""
        self._is_valid = False
        self._arrow_meta = {}
        self._build_ui()
        self._refresh_history()

    # ── UI construction ──────────────────────────────────────────────────────

    def _build_ui(self):
        left = tk.Frame(self, padx=8, pady=8)
        left.pack(side=tk.LEFT, fill=tk.BOTH)
        right = tk.Frame(self, padx=8, pady=8)
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self._build_image_panel(left)
        self._build_annotation_panel(left)
        self._build_query_panel(right)
        self._build_result_panel(right)
        self._build_judgment_panel(right)
        self._build_history_panel(right)

    def _build_image_panel(self, parent):
        tk.Button(parent, text="选择图片", command=self._select_image).pack(anchor="w")
        self._path_label = tk.Label(parent, text="未选择图片", fg="gray", wraplength=380, justify="left")
        self._path_label.pack(anchor="w", pady=(2, 6))
        self._canvas = tk.Canvas(parent, width=PREVIEW_SIZE[0], height=PREVIEW_SIZE[1], bg="#e0e0e0", relief="sunken")
        self._canvas.pack()

    def _build_annotation_panel(self, parent):
        frame = tk.LabelFrame(parent, text="图片标注信息", padx=6, pady=6)
        frame.pack(fill=tk.X, pady=(6, 0))
        self._category_var = tk.StringVar()
        self._size_var = tk.StringVar()
        self._color_var = tk.StringVar()
        self._ground_mark_var = tk.BooleanVar()
        for label, var in (("类别", self._category_var), ("大小", self._size_var), ("颜色", self._color_var)):
            row = tk.Frame(frame)
            row.pack(fill=tk.X, pady=1)
            tk.Label(row, text=f"箭头{label}：", width=8, anchor="w").pack(side=tk.LEFT)
            tk.Entry(row, textvariable=var, width=28).pack(side=tk.LEFT)
        tk.Checkbutton(frame, text="有地面标识", variable=self._ground_mark_var).pack(anchor="w", pady=(4, 0))

    def _build_query_panel(self, parent):
        tk.Label(parent, text="用户语义输入：").pack(anchor="w")
        self._query_var = tk.StringVar()
        tk.Entry(parent, textvariable=self._query_var, width=55).pack(fill=tk.X, pady=(0, 6))
        self._btn_recognize = tk.Button(parent, text="开始识别", command=self._recognize)
        self._btn_recognize.pack(anchor="w")

    def _build_result_panel(self, parent):
        frame = tk.LabelFrame(parent, text="模型结果", padx=6, pady=6)
        frame.pack(fill=tk.X, pady=6)
        self._raw_label = tk.Label(frame, text="原始输出：", anchor="w")
        self._raw_label.pack(fill=tk.X)
        self._parsed_label = tk.Label(frame, text="解析编号：", anchor="w")
        self._parsed_label.pack(fill=tk.X)
        self._valid_label = tk.Label(frame, text="输出合法：", anchor="w")
        self._valid_label.pack(fill=tk.X)

    def _build_judgment_panel(self, parent):
        frame = tk.LabelFrame(parent, text="人工判定", padx=6, pady=6)
        frame.pack(fill=tk.X, pady=4)

        self._judgment_var = tk.StringVar(value="正确")
        for v in ("正确", "错误", "不确定"):
            tk.Radiobutton(frame, text=v, variable=self._judgment_var, value=v).pack(side=tk.LEFT)

        row = tk.Frame(frame)
        row.pack(fill=tk.X, pady=(4, 0))
        tk.Label(row, text="正确编号：").pack(side=tk.LEFT)
        self._correct_var = tk.StringVar()
        tk.Entry(row, textvariable=self._correct_var, width=6).pack(side=tk.LEFT, padx=(0, 12))
        tk.Label(row, text="备注：").pack(side=tk.LEFT)
        self._notes_var = tk.StringVar()
        tk.Entry(row, textvariable=self._notes_var, width=24).pack(side=tk.LEFT)

        tk.Button(frame, text="保存记录", command=self._save_record).pack(anchor="e", pady=(4, 0))

    def _build_history_panel(self, parent):
        frame = tk.LabelFrame(parent, text="历史记录", padx=6, pady=6)
        frame.pack(fill=tk.BOTH, expand=True, pady=4)

        cols = ("id", "timestamp", "image_filename", "user_query", "parsed_number", "is_valid", "judgment")
        col_names = ("ID", "时间", "图片", "语义", "编号", "合法", "判定")
        self._tree = ttk.Treeview(frame, columns=cols, show="headings", height=8)
        widths = (40, 140, 120, 160, 50, 50, 60)
        for col, name, w in zip(cols, col_names, widths):
            self._tree.heading(col, text=name)
            self._tree.column(col, width=w, minwidth=w)
        scrollbar = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self._tree.yview)
        self._tree.configure(yscrollcommand=scrollbar.set)
        self._tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        tk.Button(parent, text="导出 CSV", command=self._export_csv).pack(anchor="e")

    # ── Actions ───────────────────────────────────────────────────────────────

    def _select_image(self):
        path = filedialog.askopenfilename(filetypes=[("图片文件", "*.jpg *.jpeg *.png")])
        if not path:
            return
        self._image_path = path
        self._path_label.config(text=path, fg="black")
        self._show_preview(path)

    def _show_preview(self, path):
        img = Image.open(path)
        img.thumbnail(PREVIEW_SIZE)
        self._tk_img = ImageTk.PhotoImage(img)
        self._canvas.config(width=self._tk_img.width(), height=self._tk_img.height())
        self._canvas.create_image(0, 0, anchor="nw", image=self._tk_img)

    def _recognize(self):
        if not self._image_path:
            messagebox.showwarning("提示", "请先选择图片")
            return
        query = self._query_var.get().strip()
        if not query:
            messagebox.showwarning("提示", "请输入用户语义")
            return
        self._btn_recognize.config(state=tk.DISABLED, text="识别中…")
        arrow_meta = {
            "category": self._category_var.get().strip(),
            "size": self._size_var.get().strip(),
            "color": self._color_var.get().strip(),
            "has_ground_mark": self._ground_mark_var.get(),
        }
        threading.Thread(target=self._do_recognize, args=(self._image_path, query, arrow_meta), daemon=True).start()

    def _do_recognize(self, image_path, query, arrow_meta):
        try:
            raw, parsed, is_valid = call_model(image_path, query, arrow_meta)
        except Exception as e:
            self.after(0, self._on_error, str(e))
            return
        self._arrow_meta = arrow_meta
        self.after(0, self._on_result, raw, parsed, is_valid)

    def _on_result(self, raw, parsed, is_valid):
        self._raw_output, self._parsed_number, self._is_valid = raw, parsed, is_valid
        self._raw_label.config(text=f"原始输出：{raw}")
        self._parsed_label.config(text=f"解析编号：{parsed or '（无法解析）'}")
        color = "green" if is_valid else "red"
        self._valid_label.config(text=f"输出合法：{'是' if is_valid else '否'}", fg=color)
        self._btn_recognize.config(state=tk.NORMAL, text="开始识别")

    def _on_error(self, msg):
        self._btn_recognize.config(state=tk.NORMAL, text="开始识别")
        messagebox.showerror("调用失败", msg)

    def _save_record(self):
        if not self._image_path or not self._raw_output:
            messagebox.showwarning("提示", "请先完成一次识别")
            return
        db.save_record(
            image_path=self._image_path,
            image_filename=os.path.basename(self._image_path),
            user_query=self._query_var.get().strip(),
            raw_output=self._raw_output,
            parsed_number=self._parsed_number,
            is_valid=self._is_valid,
            judgment=self._judgment_var.get(),
            correct_number=self._correct_var.get().strip(),
            notes=self._notes_var.get().strip(),
            arrow_category=self._arrow_meta.get("category", ""),
            arrow_size=self._arrow_meta.get("size", ""),
            arrow_color=self._arrow_meta.get("color", ""),
            has_ground_mark=self._arrow_meta.get("has_ground_mark", False),
        )
        self._refresh_history()
        messagebox.showinfo("保存成功", "记录已保存")

    def _refresh_history(self):
        self._tree.delete(*self._tree.get_children())
        for r in db.get_all_records():
            self._tree.insert("", tk.END, values=(
                r["id"], r["timestamp"], r["image_filename"],
                r["user_query"], r["parsed_number"],
                "是" if r["is_valid"] else "否", r["judgment"],
            ))

    def _export_csv(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV 文件", "*.csv")])
        if not path:
            return
        count = db.export_csv(path)
        messagebox.showinfo("导出完成", f"已导出 {count} 条记录到 {path}")
