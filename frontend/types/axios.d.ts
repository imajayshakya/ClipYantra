/// <reference types="axios" />

declare module 'axios' {
  export = axios;
  export as namespace axios;

  namespace axios {
    export interface AxiosStatic extends AxiosInstance {
      create(config?: AxiosRequestConfig): AxiosInstance;
      CancelToken: CancelStatic;
      Cancel: typeof Cancel;
      isCancel: typeof isCancel;
      all: typeof all;
      spread: typeof spread;
      toFormData: typeof toFormData;
      AxiosHeaders: typeof AxiosHeaders;
      formToJSON: typeof formToJSON;
      AxiosError: typeof AxiosError;
    }

    export interface AxiosInstance {
      (config: AxiosRequestConfig): AxiosPromise;
      (url: string, config?: AxiosRequestConfig): AxiosPromise;
      defaults: AxiosDefaults;
      interceptors: {
        request: AxiosInterceptorManager<AxiosRequestConfig>;
        response: AxiosInterceptorManager<AxiosResponse>;
      };
      getUri(config?: AxiosRequestConfig): string;
      request<T = any, R = AxiosResponse<T>, D = any>(config: AxiosRequestConfig<D>): Promise<R>;
      get<T = any, R = AxiosResponse<T>, D = any>(
        url: string,
        config?: AxiosRequestConfig<D>
      ): Promise<R>;
      delete<T = any, R = AxiosResponse<T>, D = any>(
        url: string,
        config?: AxiosRequestConfig<D>
      ): Promise<R>;
      head<T = any, R = AxiosResponse<T>, D = any>(
        url: string,
        config?: AxiosRequestConfig<D>
      ): Promise<R>;
      options<T = any, R = AxiosResponse<T>, D = any>(
        url: string,
        config?: AxiosRequestConfig<D>
      ): Promise<R>;
      post<T = any, R = AxiosResponse<T>, D = any>(
        url: string,
        data?: D,
        config?: AxiosRequestConfig<D>
      ): Promise<R>;
      put<T = any, R = AxiosResponse<T>, D = any>(
        url: string,
        data?: D,
        config?: AxiosRequestConfig<D>
      ): Promise<R>;
      patch<T = any, R = AxiosResponse<T>, D = any>(
        url: string,
        data?: D,
        config?: AxiosRequestConfig<D>
      ): Promise<R>;
    }

    export interface AxiosRequestConfig<D = any, P = any> {
      url?: string;
      method?: string;
      baseURL?: string;
      transformRequest?: AxiosRequestTransformer | AxiosRequestTransformer[];
      transformResponse?: AxiosResponseTransformer | AxiosResponseTransformer[];
      headers?: AxiosRequestHeaders;
      params?: P;
      paramsSerializer?: AxiosParamsSerializer;
      data?: D;
      timeout?: number;
      timeoutErrorMessage?: string;
      withCredentials?: boolean;
      adapter?: AxiosAdapter;
      auth?: AxiosBasicCredentials;
      responseType?: ResponseType;
      xsrfCookieName?: string;
      xsrfHeaderName?: string;
      onUploadProgress?: (progressEvent: AxiosProgressEvent) => void;
      onDownloadProgress?: (progressEvent: AxiosProgressEvent) => void;
      maxContentLength?: number;
      maxBodyLength?: number;
      validateStatus?: ((status: number) => boolean) | null;
      maxRedirects?: number;
      socketPath?: string | null;
      httpAgent?: any;
      httpsAgent?: any;
      proxy?: AxiosProxyConfig | false;
      cancelToken?: CancelToken;
      decompress?: boolean;
      insecureHTTPParser?: boolean;
      transitional?: TransitionalOptions;
      env?: { FormData?: any; Blob?: any };
      formSerializer?: FormSerializerOptions;
      metadata?: any;
      _retry?: boolean;
    }

    export interface AxiosResponse<T = any, D = any, H = any, P = any> {
      data: T;
      status: number;
      statusText: string;
      headers: AxiosResponseHeaders;
      config: InternalAxiosRequestConfig<D, P>;
      request?: any;
    }

    export interface AxiosError<T = unknown, D = any, P = any> extends Error {
      name: 'AxiosError';
      message: string;
      config?: InternalAxiosRequestConfig<D, P>;
      code?: string;
      request?: any;
      response?: AxiosResponse<T, D, H, P>;
      isAxiosError: boolean;
      toJSON: () => object;
    }

    export interface InternalAxiosRequestConfig<D = any, P = any> extends AxiosRequestConfig<D, P> {
      headers: AxiosRequestHeaders;
    }

    export interface AxiosProgressEvent {
      loaded: number;
      total?: number;
      progress?: number;
      bytes: number;
      rate?: number;
      estimated?: number;
      upload?: boolean;
      download?: boolean;
      event?: any;
      lengthComputable: boolean;
    }

    export interface AxiosRequestTransformer {
      (this: InternalAxiosRequestConfig, data: any, headers: AxiosRequestHeaders): any;
    }

    export interface AxiosResponseTransformer {
      (
        this: InternalAxiosRequestConfig,
        data: any,
        headers: AxiosResponseHeaders,
        status?: number
      ): any;
    }

    export interface AxiosAdapter {
      (config: InternalAxiosRequestConfig): AxiosPromise;
    }

    export interface AxiosBasicCredentials {
      username: string;
      password: string;
    }

    export interface AxiosProxyConfig {
      host: string;
      port: number;
      auth?: AxiosBasicCredentials;
      protocol?: string;
    }

    export type Method =
      | 'GET'
      | 'DELETE'
      | 'HEAD'
      | 'OPTIONS'
      | 'POST'
      | 'PUT'
      | 'PATCH'
      | 'PURGE'
      | 'LINK'
      | 'UNLINK'
      | 'QUERY';

    export type ResponseType =
      'arraybuffer' | 'blob' | 'document' | 'json' | 'text' | 'stream' | 'formdata';

    export interface TransitionalOptions {
      silentJSONParsing?: boolean;
      forcedJSONParsing?: boolean;
      clarifyTimeoutError?: boolean;
      legacyInterceptorReqResOrdering?: boolean;
      advertiseZstdAcceptEncoding?: boolean;
      validateStatusUndefinedResolves?: boolean;
      encodeBasicAuthUsername?: boolean;
    }

    export interface AxiosInterceptorManager<V> {
      use(onFulfilled?: (value: V) => V | Promise<V>, onRejected?: (error: any) => any): number;
      eject(id: number): void;
      clear(): void;
    }

    export interface AxiosRequestHeaders {
      [key: string]: any;
    }

    export interface AxiosResponseHeaders {
      [key: string]: any;
    }

    export interface RawAxiosRequestHeaders {
      [key: string]: any;
    }

    export interface RawAxiosResponseHeaders {
      [key: string]: any;
    }

    export interface AxiosDefaults<D = any, P = any> extends Omit<
      AxiosRequestConfig<D, P>,
      'headers'
    > {
      headers: {
        common: RawAxiosRequestHeaders;
        get: RawAxiosRequestHeaders;
        post: RawAxiosRequestHeaders;
        put: RawAxiosRequestHeaders;
        patch: RawAxiosRequestHeaders;
        delete: RawAxiosRequestHeaders;
        head: RawAxiosRequestHeaders;
        options: RawAxiosRequestHeaders;
        purge: RawAxiosRequestHeaders;
        link: RawAxiosRequestHeaders;
        unlink: RawAxiosRequestHeaders;
        query: RawAxiosRequestHeaders;
      };
    }

    export interface CancelToken {
      promise: Promise<Cancel>;
      reason?: Cancel;
      throwIfRequested(): void;
    }

    export interface CancelStatic {
      new (executor: (cancel: (message?: string) => void) => void): CancelToken;
      source(): CancelTokenSource;
    }

    export interface CancelTokenSource {
      token: CancelToken;
      cancel: (message?: string) => void;
    }

    export class Cancel {
      message?: string;
      constructor(message?: string);
    }

    export function isCancel(value: any): boolean;
    export function all<T>(values: (T | Promise<T>)[]): Promise<T[]>;
    export function spread<T, R>(callback: (...args: T[]) => R): (array: T[]) => R;
    export function toFormData(obj: any, formData?: any): any;
    export function AxiosHeaders(headers?: any): any;
    export const AxiosHeaders: any;
    export function formToJSON(formData: FormData): any;
    export function AxiosError(): any;
    export const AxiosError: any;

    // Type aliases
    export type AxiosPromise<T = any, D = any, P = any> = Promise<AxiosResponse<T, D, {}, P>>;
    export type AxiosParamsSerializer = (params: any) => string;
    export type FormSerializerOptions = any;
    export type AxiosRequestHeaders = any;
    export type AxiosResponseHeaders = any;
    export type RawAxiosRequestHeaders = any;
    export type RawAxiosResponseHeaders = any;
  }
}
