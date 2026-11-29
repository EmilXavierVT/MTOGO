package app.exceptions;

public class ApiException extends RuntimeException {
    private final int code;
    private final String errorCode;

    public ApiException(int code, String msg){
        this(code, switch (code) {
            case 400 -> "INVALID_REQUEST";
            case 401 -> "SIGN_IN_REQUIRED";
            case 403 -> "ACCESS_DENIED";
            case 404 -> "NOT_FOUND";
            case 409 -> "CONFLICT";
            case 402 -> "PAYMENT_DECLINED";
            default -> "GENERAL_ERROR";
        }, msg);
    }
    public ApiException(int code, String errorCode, String msg) {
        super(msg);
        this.code = code;
        this.errorCode = errorCode;
    }
    public String getErrorCode() { return errorCode; }
    public int getCode(){
        return code;
    }
}