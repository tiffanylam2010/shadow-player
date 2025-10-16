import json
import time
import wx
import wx.media

import os
import wx.lib.mixins.listctrl as listmix

class MyListCtrl(wx.ListCtrl, listmix.ListCtrlAutoWidthMixin, listmix.TextEditMixin):
    def __init__(self, parent):
        super().__init__(parent, style=wx.LC_REPORT)
        listmix.ListCtrlAutoWidthMixin.__init__(self)
        listmix.TextEditMixin.__init__(self)

        self.selectedIndex = 0
        self.filename = ""
        self.duration = 0
        self.lasttime_click = 0
        self.rows = []

        # 添加列
        self.InsertColumn(0, "index", width=100)
        self.InsertColumn(1, "starttime", width=100)
        self.InsertColumn(2, "duration", width=100)  
        self.InsertColumn(3, "text")


        # 设置初始行样式
        self.UpdateRowStyles()

        # 右键菜单
        self.Bind(wx.EVT_RIGHT_DOWN, self.OnRightClick)
        self.Bind(wx.EVT_LIST_BEGIN_LABEL_EDIT, self.OnBeginLabelEdit)
        self.Bind(wx.EVT_LIST_END_LABEL_EDIT, self.OnEditDone)        
        
    def MovePosition(self, delta):
        if self.selectedIndex <= 0:
            return
        
        start = self.rows[self.selectedIndex][0]
        newstart = start + delta
        
        prevpos = self.rows[self.selectedIndex-1][0]
        if self.selectedIndex < len(self.rows) - 1:
            nextpos = self.rows[self.selectedIndex+1][0]
        else:
            nextpos = self.duration
        if prevpos < newstart < nextpos:
            self.rows[self.selectedIndex][0] = newstart
            self.updateRowsTime([self.selectedIndex-1, self.selectedIndex])
            self.saveSubFile()
        else:
            print(f"skip MovePosition {prevpos}, {newstart}, {nextpos}")
    # def MovePositionPrev(self, delta):
        
        # if self.selectedIndex <= 0:
        #     return
        # start = self.rows[self.selectedIndex][0]
        # newstart = max(0, start-delta)
        # prevstart = self.rows[self.selectedIndex-1][0]
        
        # if newstart <= prevstart:
        #     return
        
        # self.rows[self.selectedIndex][0] = newstart
        # # starttime & duration changes
        # self.updateRowsTime([self.selectedIndex-1, self.selectedIndex])
        # # self.SetItem(row, col, "新的内容")
        # self.saveSubFile()

    # def MovePositionNext(self, delta):
    #     if self.selectedIndex + 1 >= len(self.rows):
    #         return
    #     start = self.rows[self.selectedIndex+1][0]
    #     newstart = min(self.duration, start-delta)

    #     if self.selectedIndex + 2 < len(self.rows):
    #         nextstart = self.rows[self.selectedIndex+2][0]
    #         if newstart >= nextstart:
    #             return

    #     self.rows[self.selectedIndex+1][0] = newstart
    #     self.updateRowsTime([self.selectedIndex, self.selectedIndex+1])
    #     self.saveSubFile()

    def updateRowsTime(self, indexes):
        for index in indexes:
            pos, text = self.rows[index]

            if index < len(self.rows):
                nextpos = self.rows[index+1][0]
            else:
                nextpos = self.duration
            delta = nextpos - pos
            self.SetItem(index, 1, self.pos_to_tm(pos))
            self.SetItem(index, 2, self.pos_to_tm(delta))

    def getPlayPosRange(self):
        pos, text = self.rows[self.selectedIndex]
        if self.selectedIndex == len(self.rows) - 1:
            end = self.duration
        else:
            end = self.rows[self.selectedIndex+1][0]
        return (pos, end)
    
    def OnBeginLabelEdit(self, event):
        col = event.GetColumn()  # 获取列索引
        row = event.GetIndex()
        # print(f"OnBeginLabelEdit {row}, {col}, {self.lasttime_click}, {time.time() - self.lasttime_click}")
        if col != 3:
            event.Veto()  # 阻止编辑
            if time.time() - self.lasttime_click < 0.80:
                # double click
                # self.on_double_click(row)
                print(f"double click {row}")
                self.lasttime_click = 0
                self.OnDoubleClick(row)
            else:
                self.lasttime_click = time.time()
        else:
            event.Skip()  # 允许编辑

    def OnDoubleClick(self, row):
        indexes = [row, self.selectedIndex]
        self.selectedIndex = row
        self.UpdateRowStyles(indexes)
        self.Parent.ReplayByRow()
        
    
    def OnEditDone(self, event):
        col = event.GetColumn()
        row = event.GetIndex()
        new_value = event.GetLabel()

        print(f"编辑完成 - 行: {row}, 列: {col}, 新内容: {new_value}")
        self.rows[row][1] = new_value
        self.saveSubFile()

    # 右键菜单
    def OnRightClick(self, event):
        pos = event.GetPosition()
        item, flags = self.HitTest(pos)
        if item != wx.NOT_FOUND:
            menu = wx.Menu()
            delete_item = menu.Append(wx.ID_ANY, "删除")
            self.Bind(wx.EVT_MENU, lambda evt, row=item: self.DeleteRow(row), delete_item)
            self.PopupMenu(menu)
            menu.Destroy()
        else:
            event.Skip()

        # row = event.GetIndex()
        # if 0 <= row < len(self.rows):
        #     menu = wx.Menu()
        #     delete_item = menu.Append(wx.ID_ANY, "删除")
        #     self.Bind(wx.EVT_MENU, lambda evt, row=row: self.DeleteRow(row), delete_item)
        #     self.PopupMenu(menu)
        #     menu.Destroy()
        # else:
        #     event.Skip()

    # 重新加载
    def ResetAllRows(self, filename, duration):
        self.filename = filename
        self.duration = duration
        self.rows = []
        
        if os.path.exists(filename):
            with open(filename) as fd:
                self.rows = json.loads(fd.read())
                for line in fd:
                    # pos,text
                    if line.strip():
                        pos, text = line.strip.split(",", 1) 
                        self.rows.append( (int(pos), text) )


        if not self.rows:
            self.rows.append( [0, ""] )

        self.selectedIndex = 0
        self.RefreshTable()
        
    def RefreshTable(self):
        self.DeleteAllItems()

        for row, (pos, text) in enumerate(self.rows):
            if row + 1 < len(self.rows):
                next_pos = self.rows[row+1][0]
                delta = self.pos_to_tm(next_pos - pos)
            else:
                print(f"{self.duration} - {pos} ")
                delta = self.pos_to_tm(self.duration - pos)
            tm = self.pos_to_tm(pos)
            self.AddRow( [ f"{row+1}", f"{tm}", f"{delta}", f"{text}" ] )

        self.UpdateRowStyles()
        self.EnsureVisible(self.selectedIndex)

    def CutRow(self, pos):
        # 点击，增加分隔点
        index = 0
        for i in range(0, len(self.rows)):
            _next_pos, _ = self.rows[i]
            if pos >= _next_pos:
                index = i
            else:
                break
        
        self.rows.insert(index+1, [pos, ""])
        self.selectedIndex += 1
        self.saveSubFile()
        self.RefreshTable()     
        # if self.selectedIndex >= len(self.rows):
        #     self.selectedIndex = len(self.rows) - 1
        # self.Parent.ReplayByRow()

    # 添加行
    def AddRow(self, data, index=-1):
        if index == -1:
            index = self.InsertItem(self.GetItemCount(), data[0])
        for col, value in enumerate(data[1:], start=1):
            self.SetItem(index, col, value)


    # 删除指定行
    def DeleteRow(self, index):
    #     self.DeleteItem(row)
    #     self.UpdateRowStyles()
    # def delRow(self, index):
        print(f"delRow begin. {index}, {len(self.rows)}")
        if index == len(self.rows) - 1:
            # 最后一行不能删除
            print(f"delRow fail: cannot delete the last row")
            return
        else:
            delrow = self.rows[index]
            nextrow = self.rows[index+1]
            nextrow[0] = delrow[0]
            nextrow[1] = delrow[1] +" " + nextrow[1]
            self.rows.pop(index)
            print(f"delRow Suc. now len:{len(self.rows)}")

            self.RefreshTable()
            self.saveSubFile()

    # 更新行样式
    def UpdateRowStyles(self, indexes=None):
        def _update_by_row(i):
            # if i == 0:
            #     # 第一行灰色
            #     self.SetItemTextColour(i, wx.Colour(128,128,128))
            #     font = self.GetFont()
            #     self.SetItemFont(i, font)
            if i == self.selectedIndex:
                # 第二行红色粗体
                self.SetItemTextColour(i, wx.RED)
                font = wx.Font(16, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD)
                self.SetItemFont(i, font)
            else:
                # 其他行黑色普通
                self.SetItemTextColour(i, wx.BLACK)
                font = self.GetFont()
                self.SetItemFont(i, font)

        if indexes:
            for i in indexes:
                _update_by_row(i)
        
        for i in range(self.GetItemCount()):
            _update_by_row(i)



            
    def tm_to_pos(self, tm):
        min, substr = tm.split(":", 1)
        sec, mic = substr.split(".", 1)
        return int(min) * 60 * 1000 + int(sec)*1000 + int(mic) 
    
    def pos_to_tm(self, pos):
        mic = pos % 1000
        min = pos // 1000 // 60
        sec = (pos // 1000)  % 60
        return "%d:%02d.%03d" % (min, sec, mic)

    def tm_delta(self, tm1, tm2):
        pos = self.tm_to_pos(tm1) - self.tm_to_pos(tm2)
        return self.pos_to_tm(pos)
    
    def saveSubFile(self):
        with open(self.filename, "w") as fd:
            fd.write(json.dumps(self.rows))
    def getPlayPosRange(self):
        pos, text = self.rows[self.selectedIndex]
        if self.selectedIndex == len(self.rows) - 1:
            end = self.duration
        else:
            end = self.rows[self.selectedIndex+1][0]
        return (pos, end)
    
class AudioPlayerPanel(wx.Panel):
    def __init__(self, parent):
        wx.Panel.__init__(self, parent, -1, style=wx.WANTS_CHARS)

        # Buttons
        self.btn_load = wx.Button(self, label="加载 MP3")
        self.btn_play_prev = wx.Button(self, label="<-")
        self.btn_play = wx.Button(self, label="播放")
        self.btn_play_next = wx.Button(self, label="->")
        self.btn_speed = wx.Button(self, label="速度: 1.0x")
        self.btn_cut = wx.Button(self, label="切割") # 再加一个精准控制
        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        btn_sizer.Add(self.btn_load, 1)
        btn_sizer.Add(self.btn_play_prev, 1)
        btn_sizer.Add(self.btn_play, 1)
        btn_sizer.Add(self.btn_play_next, 1)
        btn_sizer.Add(self.btn_speed, 1)
        btn_sizer.Add(self.btn_cut, 1)

        self.table = MyListCtrl(self)

        self.progress = wx.Gauge(self, range=100, size=(300, 5))
        self.timer_progress = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self.on_timer_progress, self.timer_progress)
        self.play_pause_time = 0

        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(self.table, 1, wx.EXPAND, 20)
        sizer.Add(self.progress, 0, wx.EXPAND| wx.ALL, 20)
        sizer.Add(btn_sizer, 0)
        self.SetSizer(sizer)
        self.SetAutoLayout(True)

        self.media_ctrl = wx.media.MediaCtrl(self, style=wx.SIMPLE_BORDER)
        # self.media_ctrl.Bind(wx.media.EVT_MEDIA_LOADED, self.on_media_loaded) # 事件不生效
        self.timer_media_loaded = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self.on_timer_media_loaded, self.timer_media_loaded)

        # Bind events
        self.btn_load.Bind(wx.EVT_BUTTON, self.on_load)
        self.btn_play.Bind(wx.EVT_BUTTON, self.on_play_pause)
        self.btn_speed.Bind(wx.EVT_BUTTON, self.on_speed_toggle)
        self.btn_cut.Bind(wx.EVT_BUTTON, self.on_cut)
        self.btn_play_prev.Bind(wx.EVT_BUTTON, self.on_move_prev)
        self.btn_play_next.Bind(wx.EVT_BUTTON, self.on_move_next)




        self.loaded_mp3_file = ""
        self.subtitle_file = ""
        self.loaded = False

        self.playing = False
        self.play_rate = 1.0

    def on_load(self, event):
        with wx.FileDialog(self, "选择 MP3 文件", wildcard="MP3 files (*.mp3)|*.mp3", style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST) as dlg:
            if dlg.ShowModal() == wx.ID_OK:
                path = dlg.GetPath()
                if not self.media_ctrl.Load(path):
                    wx.MessageBox(f"无法加载文件: {path}", "错误")
                    return
                self.loaded = True
                self.loaded_mp3_file = path

                self.loaded_sub_file = path[:-4] + ".txt" # replace ".mp3" to ".txt"
                # wx.MessageBox(f"成功加载: {path}", "信息")
                self.timer_media_loaded.Start(100)


    def on_timer_media_loaded(self, event):
        print(f"total len:{self.media_ctrl.Length()}")
        if self.media_ctrl.Length() > 0:
            self.timer_media_loaded.Stop()
            self.table.ResetAllRows(self.loaded_sub_file, self.media_ctrl.Length())

    @property
    def play_range(self):
        return self.table.getPlayPosRange()
    
    def on_play_pause(self, event):
        if not self.loaded_mp3_file:
            wx.MessageBox("请先加载一个 MP3 文件", "提示")
            return
        
        if not self.playing:
            start, stop = self.play_range
            self.media_ctrl.Seek(start)
            self.play_pause_time = 0
            self.media_ctrl.Play()
            self.media_ctrl.SetPlaybackRate(self.play_rate)
            self.btn_play.SetLabel("暂停")
            self.timer_progress.Start(50)
            
        else:
            self.media_ctrl.Pause()
            self.btn_play.SetLabel("播放")
            self.timer_progress.Stop()
        self.playing = not self.playing

    def on_speed_toggle(self, event):
        if not self.loaded:
            wx.MessageBox("请先加载音频", "提示")
            return
        self.play_rate = 0.8 if self.play_rate == 1.0 else 1.0
        self.media_ctrl.SetPlaybackRate(self.play_rate)
        self.btn_speed.SetLabel(f"速度: {self.play_rate:.1f}x")

    def on_cut(self, event):
        if not self.loaded:
            return
        pos = self.media_ctrl.Tell()
        # self.cut_points.append(pos)
        print(f"记录切割点: {pos} ms", "信息")
        self.table.CutRow(pos)

    def on_move_prev(self, event):
        if not self.loaded:
            return
        self.table.MovePosition(-100)
        self.ReplayByRow()

    def on_move_next(self, event):
        if not self.loaded:
            return
        self.table.MovePosition(+100)
        self.ReplayByRow()

    def on_timer_progress(self, event):
        if self.loaded:
            pos = self.media_ctrl.Tell()
            length = self.media_ctrl.Length()
            if length > 0:
                percent = int((pos / length) * 100)
                self.progress.SetValue(percent)
            
            if self.play_pause_time > 0:
                delta = self.play_range[1] - self.play_range[0]
                if time.time() - self.play_pause_time >= delta * 1.5 / 1000:
                    self.media_ctrl.Seek(self.play_range[0])
                    self.media_ctrl.Play()
                    self.play_pause_time = 0
            elif pos >= self.play_range[1]:
                self.play_pause_time = time.time()
                self.media_ctrl.Pause()
            # playing -> pause_start_time 
                
    def ReplayByRow(self):
        if self.playing:
            start, stop = self.play_range
            self.media_ctrl.Seek(start)
            self.play_pause_time = 0
            self.media_ctrl.Play()
            self.media_ctrl.SetPlaybackRate(self.play_rate)
        else:
            self.on_play_pause(None)

class AudioPlayerFrame(wx.Frame):
    def __init__(self, parent, title="Shadow..."):
        # super().__init__(parent, -1, title=title, size=(600, 400), style=wx.DEFAULT_FRAME_STYLE | wx.STAY_ON_TOP)
        super().__init__(parent, -1, title=title, size=(600, 400))
        self.panel = AudioPlayerPanel(self)
        self.Show()

if __name__ == '__main__':
    app = wx.App(False)
    frame = AudioPlayerFrame(None)
    app.MainLoop()
