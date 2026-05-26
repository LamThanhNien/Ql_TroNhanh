export interface NotificationResponse {
  notification_id: number;
  sender_id?: number;
  receiver_id: number;
  title: string;
  content: string;
  type: number;
  reference_id?: number;
  is_read: boolean;
  created_date?: string;
}

export interface NotificationCreate {
  receiver_id: number;
  title: string;
  content: string;
  type?: number;
  reference_id?: number;
}

export interface NotificationBroadcast {
  title: string;
  content: string;
  type?: number;
  target?: string;
}
