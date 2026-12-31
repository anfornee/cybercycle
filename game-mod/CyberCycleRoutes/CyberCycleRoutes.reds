import Codeware.UI.*

// Keep input in the game session. CET polls this mailbox on its main thread.
public class CyberCycleRouteInput extends ScriptableSystem {
	private let command: String;
	private let keys: array<String>;
	private let leftShift: Bool;
	private let rightShift: Bool;
	private let scrubKey: EInputKey;
	private let scrub: String;
	private let popup: ref<CyberCycleRoutePopup>;

	public func OnAttach() {
		GameInstance.GetCallbackSystem().RegisterCallback(n"Input/Key", this, n"OnRouteKey");
	}

	private func NameCharacter(key: EInputKey) -> String {
		switch key {
			case EInputKey.IK_A: return "A";
			case EInputKey.IK_B: return "B";
			case EInputKey.IK_C: return "C";
			case EInputKey.IK_D: return "D";
			case EInputKey.IK_E: return "E";
			case EInputKey.IK_F: return "F";
			case EInputKey.IK_G: return "G";
			case EInputKey.IK_H: return "H";
			case EInputKey.IK_I: return "I";
			case EInputKey.IK_J: return "J";
			case EInputKey.IK_K: return "K";
			case EInputKey.IK_L: return "L";
			case EInputKey.IK_M: return "M";
			case EInputKey.IK_N: return "N";
			case EInputKey.IK_O: return "O";
			case EInputKey.IK_P: return "P";
			case EInputKey.IK_Q: return "Q";
			case EInputKey.IK_R: return "R";
			case EInputKey.IK_S: return "S";
			case EInputKey.IK_T: return "T";
			case EInputKey.IK_U: return "U";
			case EInputKey.IK_V: return "V";
			case EInputKey.IK_W: return "W";
			case EInputKey.IK_X: return "X";
			case EInputKey.IK_Y: return "Y";
			case EInputKey.IK_Z: return "Z";
			case EInputKey.IK_0: return "0";
			case EInputKey.IK_1: return "1";
			case EInputKey.IK_2: return "2";
			case EInputKey.IK_3: return "3";
			case EInputKey.IK_4: return "4";
			case EInputKey.IK_5: return "5";
			case EInputKey.IK_6: return "6";
			case EInputKey.IK_7: return "7";
			case EInputKey.IK_8: return "8";
			case EInputKey.IK_9: return "9";
			case EInputKey.IK_Space: return " ";
			case EInputKey.IK_Minus: return "-";
			case EInputKey.IK_NumMinus: return "-";
		}
		return "";
	}

	private func NameKey(key: EInputKey, press: Bool) -> Bool {
		let character: String;
		if Equals(key, EInputKey.IK_Enter) {
			if !press { ArrayPush(this.keys, "done"); }
			return true;
		}
		if !press { return false; }
		if Equals(key, EInputKey.IK_Backspace) {
			ArrayPush(this.keys, "prev");
			return true;
		}
		character = this.NameCharacter(key);
		if Equals(character, "") { return false; }
		if this.leftShift || this.rightShift {
			ArrayPush(this.keys, "upper:" + character);
		} else {
			ArrayPush(this.keys, "type:" + character);
		}
		return true;
	}

	private cb func OnRouteKey(evt: ref<KeyInputEvent>) {
		let key = evt.GetKey();
		let press = Equals(evt.GetAction(), EInputAction.IACT_Press);
		let release = Equals(evt.GetAction(), EInputAction.IACT_Release);
		if !press && !release { return; }
		if Equals(key, EInputKey.IK_LShift) { this.leftShift = press; }
		if Equals(key, EInputKey.IK_RShift) { this.rightShift = press; }
		if release && Equals(key, this.scrubKey) { this.scrub = ""; }
		if !this.Visible() {
			if press && Equals(key, EInputKey.IK_F8) { this.command = "rides"; }
			if release && Equals(key, EInputKey.IK_Pad_LeftThumb) { this.command = "rideStick"; }
			if press && Equals(key, EInputKey.IK_F7) { this.command = "open"; }
			if release && Equals(key, EInputKey.IK_Pad_RightThumb) { this.command = "stick"; }
			return;
		}
		if !this.popup.Topmost() { this.scrub = ""; return; }
		if this.popup.naming && this.NameKey(key, press) { return; }
		if release {
			if Equals(key, EInputKey.IK_Pad_A_CROSS) || Equals(key, EInputKey.IK_Enter) {
				this.command = "accept";
			} else {
				if Equals(key, EInputKey.IK_Pad_B_CIRCLE) || Equals(key, EInputKey.IK_Escape) {
					this.command = "back";
				};
			};
			return;
		}
		if Equals(key, EInputKey.IK_Pad_DigitUp) || Equals(key, EInputKey.IK_Up) { this.command = "up"; }
		if Equals(key, EInputKey.IK_Pad_DigitDown) || Equals(key, EInputKey.IK_Down) { this.command = "down"; }
		if Equals(key, EInputKey.IK_Pad_DigitLeft) || Equals(key, EInputKey.IK_Left) { this.command = "left"; }
		if Equals(key, EInputKey.IK_Pad_DigitRight) || Equals(key, EInputKey.IK_Right) { this.command = "right"; }
		if Equals(key, EInputKey.IK_Pad_LeftShoulder) || Equals(key, EInputKey.IK_PageUp) { this.command = "prev"; }
		if Equals(key, EInputKey.IK_Pad_RightShoulder) || Equals(key, EInputKey.IK_PageDown) { this.command = "next"; }
		if Equals(this.command, "left") || Equals(this.command, "right") {
			this.scrubKey = key;
			this.scrub = this.command;
		} else {
			this.scrub = "";
		}
		if Equals(key, EInputKey.IK_Pad_Y_TRIANGLE) || Equals(key, EInputKey.IK_R) { this.command = "refresh"; }
	}

	public func HeldDirection() -> String {
		return this.scrub;
	}

	public func TakeCommand() -> String {
		let value: String;
		if this.Visible() && this.popup.Topmost() && this.popup.naming && ArraySize(this.keys) > 0 {
			value = this.keys[0];
			ArrayErase(this.keys, 0);
			return value;
		}
		ArrayClear(this.keys);
		value = this.command;
		this.command = "";
		return value;
	}

	public func Visible() -> Bool {
		return IsDefined(this.popup) && this.popup.ready;
	}

	public func Present() {
		let manager = CustomPopupManager.GetInstance();
		if IsDefined(manager) && manager.IsInitialized() && !this.Visible() {
			this.scrub = "";
			this.popup = new CyberCycleRoutePopup();
			manager.ShowPopup(this.popup);
		}
	}

	public func View() -> ref<CyberCycleRoutePopup> {
		return this.popup;
	}
}

public class CyberCycleRoutePopup extends InGamePopup {
	public let ready: Bool;
	public let naming: Bool;

	private let board: ref<inkCanvas>;
	private let marker: ref<inkRectangle>;
	private let crosshair: ref<inkRectangle>;
	private let dot: ref<inkRectangle>;
	private let reading: ref<inkText>;
	private let statusLine: ref<inkText>;

	public func SetNameInput(enabled: Bool) {
		this.naming = enabled;
	}

	protected cb func OnShow() {
		super.OnShow();
		this.ready = true;
	}

	protected cb func OnHide() {
		this.naming = false;
		this.ready = false;
		super.OnHide();
	}

	public func Topmost() -> Bool {
		return this.IsTopPopup();
	}

	private func Ink(tone: Int32) -> HDRColor {
		switch tone {
			case 0: return HDRColor(0.005, 0.009, 0.016, 1.0);
			case 1: return HDRColor(1.1, 0.13, 0.12, 1.0);
			case 2: return HDRColor(0.14, 1.1, 1.15, 1.0);
			case 3: return HDRColor(1.0, 0.93, 0.88, 1.0);
			case 4: return HDRColor(0.46, 0.62, 0.68, 1.0);
			case 5: return HDRColor(0.012, 0.028, 0.04, 1.0);
			case 6: return HDRColor(0.06, 0.125, 0.145, 1.0);
			default: return HDRColor(0.075, 0.02, 0.03, 1.0);
		}
	}

	public func ResetPage() {
		let root = this.GetRootCompoundWidget();
		let size = root.GetSize();
		let backdrop: ref<inkRectangle>;
		if IsDefined(this.board) {
			this.board.RemoveAllChildren();
			this.statusLine = null;
			return;
		}
		backdrop = new inkRectangle();
		backdrop.SetAnchor(inkEAnchor.Fill);
		backdrop.SetTintColor(this.Ink(0));
		backdrop.Reparent(root);
		this.board = new inkCanvas();
		this.board.SetSize(1920.0, 1080.0);
		this.board.SetAnchor(inkEAnchor.Centered);
		this.board.SetAnchorPoint(Vector2(0.5, 0.5));
		if size.X > 100.0 && size.Y > 100.0 {
			let scale = MinF(size.X / 1920.0, size.Y / 1080.0);
			this.board.SetScale(Vector2(scale, scale));
		}
		this.board.Reparent(root);
	}

	public func Box(x: Float, y: Float, width: Float, height: Float, tone: Int32) -> ref<inkRectangle> {
		let item = new inkRectangle();
		item.SetMargin(inkMargin(x, y, 0.0, 0.0));
		item.SetSize(width, height);
		item.SetTintColor(this.Ink(tone));
		item.Reparent(this.board);
		return item;
	}

	public func Label(x: Float, y: Float, size: Int32, value: String, tone: Int32) -> ref<inkText> {
		let item = new inkText();
		item.SetFontFamily("base\\gameplay\\gui\\fonts\\raj\\raj.inkfontfamily");
		item.SetFontStyle(n"Semi-Bold");
		item.SetFontSize(size);
		item.SetText(value);
		item.SetTintColor(this.Ink(tone));
		item.SetFitToContent(true);
		item.SetMargin(inkMargin(x, y, 0.0, 0.0));
		item.Reparent(this.board);
		return item;
	}

	public func Segment(x: Float, y: Float, length: Float, degrees: Float) {
		let bar = this.Box(x, y - 1.5, length + 1.0, 3.0, 2);
		bar.SetRenderTransformPivot(Vector2(0.0, 0.5));
		bar.SetRotation(degrees);
	}

	public func AddCursor() {
		this.crosshair = this.Box(0.0, 466.0, 2.0, 374.0, 1);
		this.marker = this.Box(0.0, 0.0, 19.0, 19.0, 1);
		this.dot = this.Box(0.0, 0.0, 15.0, 15.0, 1);
		this.reading = this.Label(1230.0, 333.0, 31, "", 2);
	}

	public func Inspect(mx: Float, my: Float, px: Float, py: Float, value: String) {
		this.marker.SetMargin(inkMargin(mx - 9.5, my - 9.5, 0.0, 0.0));
		this.dot.SetMargin(inkMargin(px - 7.5, py - 7.5, 0.0, 0.0));
		this.crosshair.SetMargin(inkMargin(px, 466.0, 0.0, 0.0));
		this.reading.SetText(value);
	}

	public func Status(value: String) {
		if !IsDefined(this.statusLine) {
			this.statusLine = this.Label(70.0, 907.0, 30, value, 2);
		} else {
			this.statusLine.SetText(value);
		}
	}
}

// Return a typed reference so CET can invoke the script methods directly.
@addMethod(PlayerPuppet)
public final func CyberCycleLibrary() -> ref<CyberCycleRouteInput> {
	return GameInstance.GetScriptableSystemsContainer(this.GetGame()).Get(n"CyberCycleRouteInput") as CyberCycleRouteInput;
}

@addMethod(PlayerPuppet)
public final func CyberCycleInMenu() -> Bool {
	let defs = GetAllBlackboardDefs().UI_System;
	let board = GameInstance.GetBlackboardSystem(this.GetGame()).Get(defs);
	return IsDefined(board) && board.GetBool(defs.IsInMenu);
}
